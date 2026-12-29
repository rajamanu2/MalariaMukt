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

from app.models import (
    CarePlanStep,
    CitizenDocument,
    HazardReport,
    MalariaCase,
    PatientReport,
    RRTAlert,
    ScheduledVisit,
    StockItem,
)

SUPPORTED_EXTENSIONS = {".md", ".txt", ".csv", ".json"}
STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "he", "in", "is", "it", "its", "of", "on", "or", "that", "the", "to",
    "was", "were", "will", "with", "what", "how", "when", "where", "who",
    "which", "can", "do", "does", "about", "this", "these", "those", "tell",
    "me", "please", "give", "show", "i", "we", "you", "your",
}


@dataclass
class RagChunk:
    folder: str
    file: str
    section: str
    text: str
    tokens: list[str]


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


def _stem_token(word: str) -> str:
    """Lightweight suffix normalization for English clinical/portal terms."""
    if word.endswith("tion") and len(word) > 6:
        return word[:-3]  # prevention -> prevent, protection -> protect
    if word.endswith("ment") and len(word) > 6:
        return word[:-4]  # treatment -> treat
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("ed") and len(word) > 4:
        return word[:-2]  # uploaded -> upload
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]  # reports -> report, cases -> case
    return word


def _tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [_stem_token(w) for w in words if len(w) > 1 and w not in STOPWORDS]


def _split_markdown_chunks(folder: str, rel_file: str, raw_text: str) -> list[RagChunk]:
    """Split text into section-aware chunks."""
    chunks: list[RagChunk] = []
    doc_title = ""
    current_section = "Overview"
    buffer: list[str] = []

    def flush() -> None:
        body = "\n".join(buffer).strip()
        if not body:
            return
        token_prefix = f"{rel_file} {doc_title} {current_section}".strip()
        # Split oversized sections into ~700-char paragraphs
        if len(body) <= 850:
            chunks.append(
                RagChunk(
                    folder=folder,
                    file=rel_file,
                    section=current_section,
                    text=body,
                    tokens=_tokenize(f"{token_prefix} {body}"),
                )
            )
        else:
            paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
            acc = ""
            for p in paras:
                if acc and len(acc) + len(p) > 750:
                    chunks.append(
                        RagChunk(
                            folder=folder,
                            file=rel_file,
                            section=current_section,
                            text=acc.strip(),
                            tokens=_tokenize(f"{token_prefix} {acc}"),
                        )
                    )
                    acc = p
                else:
                    acc = f"{acc}\n\n{p}".strip() if acc else p
            if acc:
                chunks.append(
                    RagChunk(
                        folder=folder,
                        file=rel_file,
                        section=current_section,
                        text=acc.strip(),
                        tokens=_tokenize(f"{token_prefix} {acc}"),
                    )
                )

    for line in raw_text.splitlines():
        heading = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
        if heading:
            flush()
            buffer.clear()
            level = len(heading.group(1))
            title_text = heading.group(2).strip()
            if level == 1 and not doc_title:
                doc_title = title_text
            current_section = title_text
        else:
            buffer.append(line)
    flush()
    return chunks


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
        return {
            "total_cases": total_cases,
            "asr_cases": asr_cases,
            "pf_cases": pf_cases,
            "pv_cases": pv_cases,
            "active_rrt_alerts": active_alerts,
            "low_stock_items": low_stock_items,
            "open_hazard_reports": open_hazard_reports,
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


def _build_patient_chunks(
    db: Session,
    abha_id: str | None,
    patient_name: str | None,
    query: str,
) -> tuple[list[RagChunk], str | None]:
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
            RagChunk(
                folder=folder_label,
                file=f"{c.case_uid}_record.txt",
                section=f"Case {c.case_uid} ({c.patient_name})",
                text=body,
                tokens=_tokenize(body),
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
                RagChunk(
                    folder=folder_label,
                    file=f"{c.case_uid}_care_plan.txt",
                    section="Care Plan & Daily Schedule",
                    text=step_text,
                    tokens=_tokenize(step_text),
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
                RagChunk(
                    folder=folder_label,
                    file=f"{c.case_uid}_visits.txt",
                    section="Follow-Up Visits",
                    text=v_text,
                    tokens=_tokenize(v_text),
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
                RagChunk(
                    folder=folder_label,
                    file=r.file_name,
                    section=f"Lab Report: {r.report_type}",
                    text=r_text,
                    tokens=_tokenize(r_text),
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
            RagChunk(
                folder=folder_label,
                file=f"{d.folder}/{d.file_name}",
                section=f"Vault: {d.title}",
                text=d_text,
                tokens=_tokenize(d_text),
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
            RagChunk(
                folder=folder_label,
                file="danger_reports.txt",
                section="Danger & Cleanup Reports",
                text=h_text,
                tokens=_tokenize(h_text),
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
) -> dict[str, Any]:
    """Retrieve grounded context/knowledge_base + patient folder passages and build an answer."""
    chunks, _ = load_corpus()
    patient_chunks, patient_snapshot = _build_patient_chunks(db, abha_id, patient_name, query)
    combined_chunks = patient_chunks + chunks

    live_stats = get_live_db_stats(db)
    q_lower = query.lower()
    wants_live_stats = any(
        kw in q_lower
        for kw in (
            "how many", "count", "stat", "live", "current", "today", "total",
            "alert", "stock", "case", "asr", "district", "status", "hazard", "cleanup",
        )
    )
    wants_patient_snapshot = bool(patient_snapshot) and any(
        kw in q_lower
        for kw in (
            "my", "me", "report", "scan", "folder", "vault", "document", "upload",
            "treatment", "dose", "medicine", "visit", "danger", "cleanup", "water",
            "mosquito", "status", "summary", "summarize", "record", "abha",
        )
    )
    hits = _bm25_search(query, combined_chunks, top_k=top_k, boost_patient=wants_patient_snapshot)

    sections: list[str] = []
    if wants_patient_snapshot and patient_snapshot:
        sections.append(patient_snapshot)
    if wants_live_stats and not abha_id:
        sections.append(
            "**Live Portal Surveillance Snapshot:** "
            f"{live_stats['total_cases']} total cases ({live_stats['asr_cases']} in ASR District; "
            f"{live_stats['pf_cases']} Pf, {live_stats['pv_cases']} Pv), "
            f"{live_stats['active_rrt_alerts']} active RRT alert(s), "
            f"{live_stats['open_hazard_reports']} open cleanup report(s), "
            f"and {live_stats['low_stock_items']} low-stock item(s)."
        )

    if hits:
        for idx, (chunk, _score) in enumerate(hits, start=1):
            clean_body = re.sub(r"\n{3,}", "\n\n", chunk.text).strip()
            if idx == 1:
                sections.append(f"**{chunk.section}** (`{chunk.folder}/{chunk.file}`):\n{clean_body}")
            else:
                # Keep secondary snippets concise
                summary_line = clean_body.splitlines()[0][:260]
                if len(clean_body) > 260:
                    summary_line += "..."
                sections.append(f"- **{chunk.section}** (`{chunk.folder}/{chunk.file}`): {summary_line}")
    else:
        sections.append(
            "I could not find an exact match in the malaria health guide. "
            "Try asking about ICMR drug regimens (Pf/Pv/severe), ASR District blocks, "
            "IHIP/ABDM FHIR sync, LLIN/IRS prevention, or portal workflows."
        )

    sources = [
        {
            "folder": chunk.folder,
            "file": chunk.file,
            "section": chunk.section,
            "score": score,
            "snippet": chunk.text[:220] + ("..." if len(chunk.text) > 220 else ""),
        }
        for chunk, score in hits
    ]

    return {
        "answer": "\n\n".join(sections),
        "sources": sources,
        "live_stats": live_stats,
    }
