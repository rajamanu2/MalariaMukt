"""Citizen Folder / Gallery Vault endpoints synced to patient-specific RAG."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CitizenDocument, MalariaCase, PatientReport
from app.report_analyzer import analyze_medical_document
from app.schemas import VaultDocumentOut

router = APIRouter(prefix="/api/vault", tags=["Citizen Folder & RAG Vault"])

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"
TEXT_EXTS = {".txt", ".csv", ".json", ".log", ".md"}


def _safe_slug(val: str, fallback: str = "unknown") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", val.strip()).strip("_")
    return cleaned or fallback


def _extract_clinical_summary(title: str, notes: str, file_name: str, raw_bytes: bytes) -> tuple[str, str, str]:
    """Extract searchable text and lightweight risk/summary for RAG indexing."""
    ext = Path(file_name).suffix.lower()
    text_body = ""
    if ext in TEXT_EXTS:
        text_body = raw_bytes.decode("utf-8", errors="ignore")[:8000]

    combined = "\n".join(p for p in [title, notes, file_name, text_body] if p).strip()
    lower = combined.lower()

    findings: list[str] = []
    risk = "Low"

    if any(k in lower for k in ["falciparum", "p.f", "pf positive", "pf band", "ring stage"]):
        findings.append("P. falciparum detected")
        risk = "High"
    if any(k in lower for k in ["vivax", "p.v", "pv positive", "pv band"]):
        findings.append("P. vivax detected")
        if risk == "Low":
            risk = "Moderate"
    if any(k in lower for k in ["negative", "no parasite", "cleared", "normal"]):
        findings.append("Negative / normal finding noted")

    hb_match = re.search(r"\bhb\b[^0-9]{0,8}(\d+(?:\.\d+)?)", lower)
    if hb_match:
        hb_val = float(hb_match.group(1))
        findings.append(f"Hb {hb_val} g/dL")
        if hb_val < 7.0:
            risk = "Critical"

    if "g6pd" in lower and "deficien" in lower:
        findings.append("G6PD deficiency flagged (Primaquine contraindicated)")
        risk = "High"

    if any(k in lower for k in ["convulsion", "altered sensorium", "coma", "severe anemia"]):
        findings.append("Severe danger signs mentioned")
        risk = "Critical"

    if findings:
        summary = "; ".join(findings) + "."
    elif notes.strip():
        summary = f"Synced to patient RAG folder: {notes.strip()[:220]}"
    else:
        summary = f"Stored in patient folder '{title}' and indexed for AI assistant."

    return combined[:8000], risk, summary


@router.get("/documents")
def list_vault_documents(
    abha_id: str,
    folder: str | None = None,
    db: Session = Depends(get_db),
):
    cases = (
        db.query(MalariaCase)
        .filter(MalariaCase.abha_id == abha_id)
        .order_by(MalariaCase.created_at.desc())
        .all()
    )
    patient_name = cases[0].patient_name if cases else ""

    vault_docs = (
        db.query(CitizenDocument)
        .filter(CitizenDocument.abha_id == abha_id)
        .order_by(CitizenDocument.created_at.desc())
        .all()
    )
    if not patient_name and vault_docs:
        patient_name = vault_docs[0].patient_name

    merged: list[VaultDocumentOut] = [
        VaultDocumentOut(
            id=d.id,
            source="vault",
            abha_id=d.abha_id,
            patient_name=d.patient_name,
            case_id=d.case_id,
            folder=d.folder,
            title=d.title,
            notes=d.notes,
            file_name=d.file_name,
            content_type=d.content_type,
            file_url=f"/api/vault/documents/{d.id}/file",
            ai_risk_level=d.ai_risk_level,
            ai_summary=d.ai_summary,
            synced_to_rag=d.synced_to_rag,
            created_at=d.created_at,
        )
        for d in vault_docs
    ]

    case_ids = [c.id for c in cases]
    if case_ids:
        case_reports = (
            db.query(PatientReport)
            .filter(PatientReport.case_id.in_(case_ids))
            .order_by(PatientReport.created_at.desc())
            .all()
        )
        case_name_map = {c.id: c.patient_name for c in cases}
        for r in case_reports:
            merged.append(
                VaultDocumentOut(
                    id=r.id,
                    source="case_report",
                    abha_id=abha_id,
                    patient_name=case_name_map.get(r.case_id, patient_name),
                    case_id=r.case_id,
                    folder=r.report_type or "Lab & RDT",
                    title=f"{r.report_type} ({r.file_name})",
                    notes=r.clinical_findings,
                    file_name=r.file_name,
                    content_type=r.content_type,
                    file_url=f"/api/cases/{r.case_id}/reports/{r.id}/file",
                    ai_risk_level=r.ai_risk_level,
                    ai_summary=r.ai_summary,
                    synced_to_rag=True,
                    created_at=r.created_at,
                )
            )

    merged.sort(key=lambda x: x.created_at, reverse=True)
    folder_counts = Counter(doc.folder for doc in merged)
    filtered = [doc for doc in merged if not folder or doc.folder == folder]

    return {
        "abha_id": abha_id,
        "patient_name": patient_name,
        "folder_path": f"patients/{_safe_slug(abha_id)}",
        "folders": [{"name": name, "count": cnt} for name, cnt in sorted(folder_counts.items())],
        "documents": [doc.model_dump(mode="json") for doc in filtered],
    }


@router.post("/documents", response_model=VaultDocumentOut, status_code=201)
async def upload_vault_document(
    abha_id: str = Form(...),
    patient_name: str = Form(...),
    folder: str = Form("Scan Reports"),
    title: str = Form(...),
    notes: str = Form(""),
    case_id: int | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if case_id is None:
        latest_case = (
            db.query(MalariaCase)
            .filter(MalariaCase.abha_id == abha_id)
            .order_by(MalariaCase.created_at.desc())
            .first()
        )
        if latest_case:
            case_id = latest_case.id

    safe_abha = _safe_slug(abha_id)
    safe_folder = _safe_slug(folder, "Scan_Reports")
    safe_name = Path(file.filename or "scan.jpg").name
    dest_dir = UPLOAD_DIR / "patients" / safe_abha / safe_folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{uuid4().hex[:8]}_{safe_name}"

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=422, detail="Uploaded file is empty — please select a valid file.")
    dest.write_bytes(raw_bytes)

    latest_case_obj = (
        db.query(MalariaCase)
        .filter(MalariaCase.id == case_id)
        .first()
        if case_id is not None
        else None
    )
    analysis = analyze_medical_document(
        file_name=safe_name,
        content_type=file.content_type or "",
        raw_bytes=raw_bytes,
        notes=notes,
        report_type=folder,
        case=latest_case_obj,
    )
    extracted_text = (analysis.get("extracted_text") or "\n".join(p for p in [title, notes, safe_name] if p))[:8000]
    risk_level = analysis["risk_level"]
    summary = analysis["summary"]

    doc = CitizenDocument(
        abha_id=abha_id.strip(),
        patient_name=patient_name.strip(),
        case_id=case_id,
        folder=folder.strip() or "Scan Reports",
        title=title.strip() or safe_name,
        notes=notes.strip(),
        file_name=safe_name,
        stored_path=str(dest),
        content_type=file.content_type or "application/octet-stream",
        extracted_text=extracted_text,
        ai_risk_level=risk_level,
        ai_summary=summary,
        synced_to_rag=True,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return VaultDocumentOut(
        id=doc.id,
        source="vault",
        abha_id=doc.abha_id,
        patient_name=doc.patient_name,
        case_id=doc.case_id,
        folder=doc.folder,
        title=doc.title,
        notes=doc.notes,
        file_name=doc.file_name,
        content_type=doc.content_type,
        file_url=f"/api/vault/documents/{doc.id}/file",
        ai_risk_level=doc.ai_risk_level,
        ai_summary=doc.ai_summary,
        synced_to_rag=doc.synced_to_rag,
        created_at=doc.created_at,
    )


@router.post("/documents/{doc_id}/ai-scan")
def rescan_vault_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(CitizenDocument).filter(CitizenDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Vault document not found")
    path = Path(doc.stored_path)
    raw_bytes = path.read_bytes() if path.exists() else b""
    case_obj = db.query(MalariaCase).filter(MalariaCase.id == doc.case_id).first() if doc.case_id else None
    analysis = analyze_medical_document(
        file_name=doc.file_name,
        content_type=doc.content_type or "",
        raw_bytes=raw_bytes,
        notes=doc.notes or "",
        report_type=doc.folder or "",
        case=case_obj,
    )
    doc.extracted_text = (analysis.get("extracted_text") or doc.extracted_text)[:8000]
    doc.ai_risk_level = analysis["risk_level"]
    doc.ai_summary = analysis["summary"]
    db.commit()
    db.refresh(doc)
    return analysis


@router.get("/documents/{doc_id}/analysis")
def get_vault_document_analysis(doc_id: int, db: Session = Depends(get_db)):
    """Return structured clinical metrics, prescription applicability, and linked KB guidance for a vault document."""
    from app.langgraph_agent import compute_clinical_metrics_and_rx
    from app.rag_engine import retrieve_report_guidance

    doc = db.query(CitizenDocument).filter(CitizenDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Vault document not found")

    path = Path(doc.stored_path)
    raw_bytes = path.read_bytes() if path.exists() else (doc.extracted_text or "").encode("utf-8")
    case_obj = db.query(MalariaCase).filter(MalariaCase.id == doc.case_id).first() if doc.case_id else None
    analysis = analyze_medical_document(
        file_name=doc.file_name,
        content_type=doc.content_type or "",
        raw_bytes=raw_bytes,
        notes=doc.notes or "",
        report_type=doc.folder or "",
        case=case_obj,
    )

    risk_metrics, prescription, what_should_be_done = compute_clinical_metrics_and_rx(
        query=f"{doc.title} {doc.notes} {analysis.get('extracted_species', '')}",
        intent="vault_analysis",
        doc_analysis=analysis,
        active_case=None,
    )
    linked_knowledge = analysis.get("kb_guidance") or retrieve_report_guidance(
        f"{analysis.get('extracted_species', '')} {' '.join(analysis.get('biomarkers') or [])}",
        top_k=2,
    )

    return {
        "doc_id": doc.id,
        "title": doc.title,
        "folder": doc.folder,
        "file_name": doc.file_name,
        "is_valid_report": analysis.get("is_valid_report", True),
        "summary": analysis.get("summary", doc.ai_summary),
        "risk_metrics": risk_metrics,
        "prescription": prescription,
        "what_should_be_done": what_should_be_done,
        "linked_knowledge": linked_knowledge,
    }


@router.get("/documents/{doc_id}/file")
def download_vault_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(CitizenDocument).filter(CitizenDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Vault document not found")
    path = Path(doc.stored_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Document file missing on disk")
    return FileResponse(path=str(path), media_type=doc.content_type, filename=doc.file_name)


@router.delete("/documents/{doc_id}")
def delete_vault_document(doc_id: int, db: Session = Depends(get_db)):
    doc = db.query(CitizenDocument).filter(CitizenDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Vault document not found")
    path = Path(doc.stored_path)
    if path.exists():
        try:
            path.unlink()
        except OSError:
            pass
    db.delete(doc)
    db.commit()
    return {"status": "deleted", "id": doc_id}
