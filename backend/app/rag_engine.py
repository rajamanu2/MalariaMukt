"""Folder-backed RAG engine reading from context/ and knowledge_base/ plus live DB stats."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.embeddings_store import SovereignEmbeddingIndex
from app.langgraph_agent import run_langgraph_agent
from app.models import (
    CarePlanStep,
    CaseResponse137,
    CitizenDocument,
    FieldInspection,
    HazardReport,
    MalariaCase,
    PatientReport,
    RRTAlert,
    ScheduledVisit,
    StockItem,
    VectorControlLog,
    WorkCalendarTask,
)
from app.nlp_chunker import (
    SemanticChunk,
    chunk_markdown_document,
    extract_clinical_entities,
    tokenize_clinical,
)

SUPPORTED_EXTENSIONS = {".md", ".txt", ".csv", ".json"}
RagChunk = SemanticChunk
_INDEX_CACHE: tuple[int, SovereignEmbeddingIndex] | None = None


def _resolve_folder(folder_name: str) -> Path | None:
    """Resolve context/ or knowledge_base/ both locally and inside Docker."""
    here = Path(__file__).resolve()
    candidates = [
        here.parents[1] / folder_name,  # /app/context in Docker
        here.parents[2] / folder_name,  # <repo>/context locally
    ]
    for path in candidates:
        if path.exists() and path.is_dir():
            return path
    return None


def _tokenize(text: str) -> list[str]:
    return tokenize_clinical(text)


def _split_markdown_chunks(folder: str, rel_file: str, raw_text: str) -> list[SemanticChunk]:
    """Split text into sentence- and table-safe semantic chunks."""
    return chunk_markdown_document(folder, rel_file, raw_text)


def load_corpus() -> tuple[list[RagChunk], list[dict[str, Any]]]:
    """Load all documents from context/ and knowledge_base/."""
    all_chunks: list[RagChunk] = []
    source_files: list[dict[str, Any]] = []

    for folder_name in ("context", "knowledge_base", "malaria_report_kb"):
        root = _resolve_folder(folder_name)
        if not root:
            continue
        for file_path in sorted(root.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
                continue
            try:
                raw = file_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(file_path.relative_to(root)).replace("\\", "/")
            file_chunks = _split_markdown_chunks(folder_name, rel, raw)
            all_chunks.extend(file_chunks)
            source_files.append(
                {
                    "folder": folder_name,
                    "file": rel,
                    "bytes": len(raw.encode("utf-8")),
                    "chunks": len(file_chunks),
                }
            )
    return all_chunks, source_files


def invalidate_embedding_cache() -> None:
    """Clear the cached embedding index so newly uploaded documents are indexed immediately."""
    global _INDEX_CACHE
    _INDEX_CACHE = None


def _extract_upload_text(file_bytes: bytes, ext: str) -> str:
    """Extract clean UTF-8 text from .md/.txt/.csv/.json or .pdf uploads."""
    if ext == ".pdf":
        try:
            import io
            from pypdf import PdfReader  # type: ignore

            reader = PdfReader(io.BytesIO(file_bytes))
            pages = [p.extract_text() or "" for p in reader.pages]
            extracted = "\n\n".join(p.strip() for p in pages if p.strip())
            if extracted:
                return extracted
        except Exception:
            pass
        # Fallback: extract printable text runs from uncompressed PDF streams
        raw_str = file_bytes.decode("latin-1", errors="ignore")
        runs = re.findall(r"[A-Za-z0-9][A-Za-z0-9 ,.;:()/%-]{12,}", raw_str)
        return "\n".join(runs[:400])
    return file_bytes.decode("utf-8", errors="ignore")


def save_uploaded_knowledge(file_bytes: bytes, filename: str, folder: str = "knowledge_base") -> dict[str, Any]:
    """Persist an uploaded circular/guideline into context/ or knowledge_base/ and refresh RAG index."""
    target_folder = folder if folder in {"knowledge_base", "context"} else "knowledge_base"
    root = _resolve_folder(target_folder)
    if not root:
        root = Path(__file__).resolve().parents[2] / target_folder
        root.mkdir(parents=True, exist_ok=True)

    ext = Path(filename).suffix.lower()
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(filename).stem).strip("_").lower() or "circular"
    out_name = f"custom_{stem}.md"
    extracted = _extract_upload_text(file_bytes, ext).strip()
    if not extracted:
        raise ValueError("Uploaded file contained no readable text.")

    md_content = (
        f"# Uploaded Government Circular: {Path(filename).name}\n\n"
        f"Source Folder: `{target_folder}`\n\n"
        f"{extracted}\n"
    )
    out_path = root / out_name
    out_path.write_text(md_content, encoding="utf-8")

    invalidate_embedding_cache()
    chunks = _split_markdown_chunks(target_folder, out_name, md_content)
    inventory = list_knowledge_sources()
    return {
        "status": "indexed",
        "folder": target_folder,
        "file": out_name,
        "chunks_added": len(chunks),
        "total_files": inventory["total_files"],
        "total_chunks": inventory["total_chunks"],
    }


def get_embedding_index() -> SovereignEmbeddingIndex:
    """Return cached SovereignEmbeddingIndex over context/knowledge_base/malaria_report_kb."""
    global _INDEX_CACHE
    chunks, files = load_corpus()
    sig = hash((len(chunks), sum(f["bytes"] for f in files)))
    if _INDEX_CACHE is None or _INDEX_CACHE[0] != sig:
        _INDEX_CACHE = (sig, SovereignEmbeddingIndex(chunks))
    return _INDEX_CACHE[1]


def list_knowledge_sources() -> dict[str, Any]:
    """Return inventory of indexed context/, knowledge_base/, and malaria_report_kb/ files."""
    chunks, files = load_corpus()
    return {
        "total_files": len(files),
        "total_chunks": len(chunks),
        "folders": ["context", "knowledge_base", "malaria_report_kb"],
        "files": files,
    }


def retrieve_report_guidance(query: str, top_k: int = 2) -> list[dict[str, str]]:
    """Retrieve grounded interpretation guidance from malaria_report_kb/ and knowledge_base/."""
    chunks, _ = load_corpus()
    report_chunks = [c for c in chunks if c.folder in {"malaria_report_kb", "knowledge_base"}]
    hits = _bm25_search(query, report_chunks, top_k=top_k)
    return [
        {
            "folder": c.folder,
            "file": c.file,
            "section": c.section,
            "snippet": c.text[:320].strip(),
        }
        for c, _score in hits
    ]


def _bm25_search(
    query: str,
    chunks: list[RagChunk],
    top_k: int = 4,
    boost_patient: bool = False,
) -> list[tuple[RagChunk, float]]:
    """Rank chunks using BM25 over the loaded corpus."""
    q_tokens = _tokenize(query)
    if not q_tokens or not chunks:
        return [(c, 0.1) for c in chunks[:top_k]]

    n_docs = len(chunks)
    avgdl = sum(len(c.tokens) for c in chunks) / max(n_docs, 1)
    df: Counter[str] = Counter()
    for c in chunks:
        for term in set(c.tokens):
            df[term] += 1

    k1 = 1.5
    b = 0.75
    scored: list[tuple[RagChunk, float]] = []

    for c in chunks:
        tf = Counter(c.tokens)
        dl = max(len(c.tokens), 1)
        score = 0.0
        header_tokens = set(_tokenize(f"{c.file} {c.section}"))
        for term in q_tokens:
            if tf[term] == 0:
                continue
            idf = math.log((n_docs - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
            num = tf[term] * (k1 + 1.0)
            den = tf[term] + k1 * (1.0 - b + b * (dl / max(avgdl, 1.0)))
            score += idf * (num / den)
            if term in header_tokens:
                score += 0.6 * idf
        # Small boost for exact substring match in section or body
        q_lower = query.lower().strip()
        if q_lower and (q_lower in c.section.lower() or q_lower in c.text.lower()):
            score += 1.5
        if boost_patient and score > 0 and c.folder.startswith("patient/"):
            score += 1.5
        if score > 0 and c.section.lower().startswith("sources"):
            score *= 0.35
        if score > 0:
            scored.append((c, round(score, 3)))

    scored.sort(key=lambda item: item[1], reverse=True)
    # File-diversity re-ranking so one multi-section file doesn't crowd out other relevant topics
    pool = scored[: max(top_k * 4, 16)]
    file_counts: Counter[str] = Counter()
    diversified: list[tuple[RagChunk, float]] = []
    for chunk, sc in pool:
        key = f"{chunk.folder}/{chunk.file}"
        adj = round(sc * (0.78 ** file_counts[key]), 3)
        file_counts[key] += 1
        diversified.append((chunk, adj))
    diversified.sort(key=lambda item: item[1], reverse=True)
    return diversified[:top_k]


def get_live_db_stats(db: Session) -> dict[str, Any]:
    """Fetch live surveillance counts from the database."""
    try:
        total_cases = db.query(func.count(MalariaCase.id)).scalar() or 0
        asr_cases = (
            db.query(func.count(MalariaCase.id))
            .filter(MalariaCase.district.ilike("%Alluri%"))
            .scalar()
            or 0
        )
        pf_cases = (
            db.query(func.count(MalariaCase.id))
            .filter(MalariaCase.species == "P. falciparum")
            .scalar()
            or 0
        )
        pv_cases = (
            db.query(func.count(MalariaCase.id))
            .filter(MalariaCase.species == "P. vivax")
            .scalar()
            or 0
        )
        active_alerts = (
            db.query(func.count(RRTAlert.id))
            .filter(RRTAlert.status != "Resolved")
            .scalar()
            or 0
        )
        low_stock_items = (
            db.query(StockItem)
            .filter(StockItem.quantity_available <= StockItem.reorder_threshold)
            .count()
        )
        open_hazard_reports = (
            db.query(func.count(HazardReport.id))
            .filter(HazardReport.status != "Cleaned")
            .scalar()
            or 0
        )
        responses_137_total = db.query(func.count(CaseResponse137.id)).scalar() or 0
        responses_137_completed = (
            db.query(func.count(CaseResponse137.id))
            .filter(CaseResponse137.overall_sla_status == "Completed (1-3-7)")
            .scalar()
            or 0
        )
        field_inspections_total = db.query(func.count(FieldInspection.id)).scalar() or 0
        field_inspections_compliant = (
            db.query(func.count(FieldInspection.id))
            .filter(FieldInspection.status == "Compliant")
            .scalar()
            or 0
        )
        pending_calendar_tasks = (
            db.query(func.count(WorkCalendarTask.id))
            .filter(WorkCalendarTask.status != "Completed")
            .scalar()
            or 0
        )
        overdue_calendar_tasks = (
            db.query(func.count(WorkCalendarTask.id))
            .filter(WorkCalendarTask.status == "Overdue")
            .scalar()
            or 0
        )
        vector_control_logs = db.query(func.count(VectorControlLog.id)).scalar() or 0
        return {
            "total_cases": total_cases,
            "asr_cases": asr_cases,
            "pf_cases": pf_cases,
            "pv_cases": pv_cases,
            "active_rrt_alerts": active_alerts,
            "low_stock_items": low_stock_items,
            "open_hazard_reports": open_hazard_reports,
            "responses_137_total": responses_137_total,
            "responses_137_completed": responses_137_completed,
            "field_inspections_total": field_inspections_total,
            "field_inspections_compliant": field_inspections_compliant,
            "pending_calendar_tasks": pending_calendar_tasks,
            "overdue_calendar_tasks": overdue_calendar_tasks,
            "vector_control_logs": vector_control_logs,
        }
    except Exception:
        return {
            "total_cases": 0,
            "asr_cases": 0,
            "pf_cases": 0,
            "pv_cases": 0,
            "active_rrt_alerts": 0,
            "low_stock_items": 0,
            "open_hazard_reports": 0,
            "responses_137_total": 0,
            "responses_137_completed": 0,
            "field_inspections_total": 0,
            "field_inspections_compliant": 0,
            "pending_calendar_tasks": 0,
            "overdue_calendar_tasks": 0,
            "vector_control_logs": 0,
        }


def _resolve_patient_abha(db: Session, abha_id: str | None, query: str) -> str | None:
    if abha_id and abha_id.strip():
        return abha_id.strip()
    m_abha = re.search(r"\b\d{2}-\d{4}-\d{4}-\d{4}\b", query)
    if m_abha:
        return m_abha.group(0)
    m_uid = re.search(r"\bMLR-[A-Z]+-\d{4}-\d+\b", query.upper())
    if m_uid:
        c = db.query(MalariaCase).filter(MalariaCase.case_uid == m_uid.group(0)).first()
        if c:
            return c.abha_id
    return None


def _make_patient_chunk(folder: str, file: str, section: str, text: str, idx: int) -> SemanticChunk:
    return SemanticChunk(
        chunk_id=f"{folder}/{file}#{idx}",
        folder=folder,
        file=file,
        section=section,
        doc_title=section,
        chunk_index=idx,
        text=text,
        tokens=_tokenize(f"{section} {text}"),
        entities=extract_clinical_entities(f"{section} {text}"),
    )


def _build_patient_chunks(
    db: Session | None,
    abha_id: str | None,
    patient_name: str | None,
    query: str,
) -> tuple[list[RagChunk], str | None]:
    if db is None:
        return [], None
    target_abha = _resolve_patient_abha(db, abha_id, query)
    if not target_abha:
        return [], None

    chunks: list[RagChunk] = []
    folder_label = f"patient/{target_abha}"

    cases = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == target_abha)
        .order_by(MalariaCase.created_at.desc())
        .all()
    )
    resolved_name = (patient_name or "").strip() or (cases[0].patient_name if cases else "")

    for c in cases:
        body = (
            f"Patient: {c.patient_name} (ABHA: {c.abha_id}, Case: {c.case_uid}). "
            f"Location: {c.village}, {c.block}, {c.district}, {c.state}. "
            f"Diagnosis: {c.test_type} - {c.species} ({c.case_classification}). "
            f"Clinical State: {c.clinical_state}. "
            f"Current Treatment Regimen: {c.regimen_name}. {c.regimen_notes}. "
            f"Primaquine progress: {c.pq_days_completed}/{c.pq_total_days} days"
            + (f" (Blocked: {c.primaquine_block_reason})" if c.primaquine_blocked else "")
            + "."
        )
        chunks.append(
            _make_patient_chunk(
                folder_label,
                f"{c.case_uid}_record.txt",
                f"Case {c.case_uid} ({c.patient_name})",
                body,
                len(chunks),
            )
        )

        steps = db.query(CarePlanStep).filter(CarePlanStep.case_id == c.id).all()
        if steps:
            step_lines = [
                f"{s.day_label} - {s.title} [{'Done' if s.completed else 'Pending'}]: {s.instructions}"
                for s in steps
            ]
            step_text = f"Care plan for {c.patient_name} ({c.case_uid}):\n" + "\n".join(step_lines)
            chunks.append(
                _make_patient_chunk(
                    folder_label,
                    f"{c.case_uid}_care_plan.txt",
                    "Care Plan & Daily Schedule",
                    step_text,
                    len(chunks),
                )
            )

        visits = db.query(ScheduledVisit).filter(ScheduledVisit.case_id == c.id).all()
        if visits:
            v_lines = [
                f"{v.visit_type} on {v.scheduled_date} ({v.time_slot}) at {v.facility_or_location} [{v.status}]"
                for v in visits
            ]
            v_text = f"Scheduled visits for {c.patient_name}:\n" + "\n".join(v_lines)
            chunks.append(
                _make_patient_chunk(
                    folder_label,
                    f"{c.case_uid}_visits.txt",
                    "Follow-Up Visits",
                    v_text,
                    len(chunks),
                )
            )

        case_reports = db.query(PatientReport).filter(PatientReport.case_id == c.id).all()
        for r in case_reports:
            extracted_snippet = ""
            if r.stored_path:
                from pathlib import Path as _Path
                from app.report_analyzer import extract_document_text

                p = _Path(r.stored_path)
                if p.exists():
                    try:
                        txt, _m, _meta = extract_document_text(r.file_name, r.content_type, p.read_bytes())
                        extracted_snippet = txt[:1000].strip()
                    except Exception:
                        pass
            r_text = (
                f"Uploaded clinical report ({r.report_type}) for {c.patient_name} ({c.abha_id}): "
                f"File {r.file_name}. Findings: {r.clinical_findings or 'None'}. "
                f"AI Risk: {r.ai_risk_level or 'N/A'}. AI Summary: {r.ai_summary or 'N/A'}. "
                + (f"Extracted Text: {extracted_snippet}" if extracted_snippet else "")
            )
            chunks.append(
                _make_patient_chunk(
                    folder_label,
                    r.file_name,
                    f"Lab Report: {r.report_type}",
                    r_text,
                    len(chunks),
                )
            )

    vault_docs = (
        db.query(CitizenDocument)
        .filter(CitizenDocument.abha_id == target_abha)
        .order_by(CitizenDocument.created_at.desc())
        .all()
    )
    if not resolved_name and vault_docs:
        resolved_name = vault_docs[0].patient_name
    for d in vault_docs:
        d_text = (
            f"Uploaded Vault Document in folder '{d.folder}' for {d.patient_name} (ABHA: {d.abha_id}): "
            f"Title: {d.title} ({d.file_name}). Notes: {d.notes or 'None'}. "
            f"AI Risk: {d.ai_risk_level or 'Low'}. Summary: {d.ai_summary}. "
            f"Content: {d.extracted_text[:1200]}"
        )
        chunks.append(
            _make_patient_chunk(
                folder_label,
                f"{d.folder}/{d.file_name}",
                f"Vault: {d.title}",
                d_text,
                len(chunks),
            )
        )

    hazards = (
        db.query(HazardReport)
        .filter(HazardReport.reporter_abha == target_abha)
        .order_by(HazardReport.created_at.desc())
        .all()
    )
    if hazards:
        h_lines = [
            f"{h.report_uid} ({h.hazard_type}, {h.severity} severity) at {h.village or h.block} "
            f"({h.latitude:.4f}, {h.longitude:.4f}) - Status: {h.status}, Team: {h.assigned_team}."
            for h in hazards
        ]
        h_text = f"Danger & cleanup reports by {resolved_name or target_abha}:\n" + "\n".join(h_lines)
        chunks.append(
            _make_patient_chunk(
                folder_label,
                "danger_reports.txt",
                "Danger & Cleanup Reports",
                h_text,
                len(chunks),
            )
        )

    snapshot_parts: list[str] = []
    if abha_id:
        display_name = resolved_name or "Citizen"
        snapshot_parts.append(f"**Patient Folder Snapshot — {display_name} (`ABHA: {target_abha}`):**")
        if cases:
            c0 = cases[0]
            snapshot_parts.append(
                f"Active case `{c0.case_uid}` ({c0.species}, **{c0.clinical_state}**): "
                f"{c0.regimen_name} (PQ {c0.pq_days_completed}/{c0.pq_total_days} days)."
            )
        total_docs = len(vault_docs) + sum(
            db.query(PatientReport).filter(PatientReport.case_id == c.id).count() for c in cases
        )
        snapshot_parts.append(f"Synced folder documents: **{total_docs}**.")
        if vault_docs:
            latest = vault_docs[0]
            risk_tag = f"[{latest.ai_risk_level}] " if latest.ai_risk_level else ""
            snapshot_parts.append(f"Latest upload: *{latest.title}* ({latest.folder}) {risk_tag}— {latest.ai_summary}")
        if hazards:
            open_h = sum(1 for h in hazards if h.status != "Cleaned")
            snapshot_parts.append(f"Cleanup/danger reports: **{len(hazards)}** total (**{open_h}** open).")

    return chunks, " ".join(snapshot_parts) if snapshot_parts else None


def answer_query(
    query: str,
    db: Session,
    top_k: int = 4,
    abha_id: str | None = None,
    patient_name: str | None = None,
    doc_id: int | None = None,
    lang_code: str = "en",
    role: str = "citizen",
    current_screen: str = "",
    disease: str | None = None,
) -> dict[str, Any]:
    """Retrieve grounded context/knowledge_base + patient folder passages via 6-node LangGraph StateGraph."""
    index = get_embedding_index()
    patient_chunks, patient_snapshot = _build_patient_chunks(db, abha_id, patient_name, query)
    live_stats = get_live_db_stats(db)

    return run_langgraph_agent(
        query=query,
        db=db,
        index=index,
        patient_chunks=patient_chunks,
        patient_snapshot=patient_snapshot,
        live_stats=live_stats,
        top_k=top_k,
        abha_id=abha_id,
        patient_name=patient_name,
        doc_id=doc_id,
        lang_code=lang_code,
        role=role,
        current_screen=current_screen,
        disease=disease,
    )
