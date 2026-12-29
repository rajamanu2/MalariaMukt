"""ICMR-NCVBDC Clinical AI Report Scanner (delegates to real OCR/PDF/KB report_analyzer)."""

from pathlib import Path

from app.models import MalariaCase, PatientReport
from app.report_analyzer import analyze_medical_document


def scan_patient_report(case: MalariaCase, report: PatientReport) -> dict:
    """Analyze the actual stored report file (OCR/PDF/DOCX/TXT) + findings without guessing."""
    path = Path(report.stored_path)
    raw_bytes = path.read_bytes() if path.exists() else b""
    result = analyze_medical_document(
        file_name=report.file_name,
        content_type=report.content_type or "",
        raw_bytes=raw_bytes,
        notes=report.clinical_findings or "",
        report_type=report.report_type or "",
        case=case,
    )
    result["report_id"] = report.id
    result["case_id"] = case.id
    return result
