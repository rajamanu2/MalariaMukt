"""Real multi-format medical report extraction (OCR, PDF, DOCX, TXT) and honest RAG-grounded analysis."""

from __future__ import annotations

import io
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps, UnidentifiedImageError

from app.models import MalariaCase

TEXT_EXTS = {".txt", ".csv", ".json", ".log", ".md"}
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif", ".tif", ".tiff"}

MEDICAL_KEYWORDS = {
    "malaria", "plasmodium", "falciparum", "vivax", "rdt", "parasite", "smear",
    "microscopy", "hemoglobin", "haemoglobin", "hb", "cbc", "wbc", "rbc", "platelet",
    "platelets", "g6pd", "bilirubin", "creatinine", "pathology", "laboratory", "lab",
    "diagnostic", "diagnostics", "specimen", "reference", "g/dl", "mg/dl", "non-reactive",
    "reactive", "negative", "positive", "not detected", "detected", "prescription",
    "artesunate", "chloroquine", "primaquine", "dengue", "widal", "typhoid", "fever",
    "patient", "blood", "antigen", "hospital", "clinic", "phc", "doctor", "tablet",
    "hematocrit", "pcv", "sgot", "sgpt", "urea", "glucose", "ns1", "igm", "igg",
    "trophozoite", "gametocyte", "schizont", "ring stage", "hrp2", "pldh",
}

NEG_RE = re.compile(
    r"\b(negative|non[- ]?reactive|not\s+detected|not\s+seen|absent|nil|cleared|"
    r"no\s+parasites?|no\s+malaria(?:l)?\s+parasites?|no\s+mp|normal)\b|\(-\)",
    re.IGNORECASE,
)
POS_RE = re.compile(
    r"(?<!not\s)\b(positive|reactive|detected|present|ring\s+stages?|ring\s+forms?|"
    r"trophozoites?|gametocytes?|schizonts?|strong\s+band|pf\s+band|pv\s+band)\b|\(\+\)|[1-4]\+|\+[1-4]",
    re.IGNORECASE,
)


def _is_image(file_name: str, content_type: str) -> bool:
    if content_type and content_type.lower().startswith("image/"):
        return True
    return Path(file_name).suffix.lower() in IMAGE_EXTS


def _ocr_pil_image(img: Image.Image) -> tuple[str, dict[str, Any]]:
    """Run Tesseract OCR on a PIL image with preprocessing; returns (text, meta)."""
    meta: dict[str, Any] = {}
    img = ImageOps.exif_transpose(img)
    w, h = img.size
    meta["width"] = w
    meta["height"] = h

    # Measure fraction of saturated colorful pixels (natural photos vs white/gray lab reports)
    try:
        hsv = img.convert("RGB")
        hsv.thumbnail((160, 160), Image.Resampling.BILINEAR)
        hsv = hsv.convert("HSV")
        pixels = list(hsv.get_flattened_data()) if hasattr(hsv, "get_flattened_data") else list(hsv.getdata())
        if pixels:
            colorful = sum(1 for _hue, sat, val in pixels if sat > 90 and val > 64)
            meta["colorful_ratio"] = round(colorful / len(pixels), 3)
    except Exception:
        meta["colorful_ratio"] = 0.0

    # Preprocess for OCR: grayscale, upscale small images, autocontrast
    proc = img.convert("L")
    short_side = min(proc.size)
    if 0 < short_side < 1000:
        scale = min(3.0, 1200.0 / short_side)
        proc = proc.resize((int(proc.width * scale), int(proc.height * scale)), Image.Resampling.BICUBIC)
    proc = ImageOps.autocontrast(proc)

    try:
        import pytesseract

        text = pytesseract.image_to_string(proc, config="--psm 6") or ""
        meta["ocr_available"] = True
        return text.strip(), meta
    except Exception as exc:
        meta["ocr_available"] = False
        meta["ocr_error"] = str(exc)
        return "", meta


def extract_document_text(file_name: str, content_type: str, raw_bytes: bytes) -> tuple[str, str, dict[str, Any]]:
    """
    Extract readable text from TXT/CSV/JSON/MD, PDF, DOCX, or Image (OCR).
    Returns (extracted_text, extraction_method, metadata).
    """
    ext = Path(file_name or "").suffix.lower()
    meta: dict[str, Any] = {"ext": ext, "bytes": len(raw_bytes)}

    if not raw_bytes:
        return "", "empty", meta

    if ext in TEXT_EXTS or (content_type or "").lower().startswith("text/"):
        text = raw_bytes.decode("utf-8", errors="ignore").strip()
        return text[:12000], "text", meta

    if ext == ".pdf" or (content_type or "").lower() == "application/pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw_bytes))
            pages_text = [p.extract_text() or "" for p in reader.pages]
            combined = "\n".join(t.strip() for t in pages_text if t.strip()).strip()
            if len(combined) >= 20:
                return combined[:12000], "pdf", meta

            # Scanned PDF fallback: OCR embedded images on first 3 pages
            ocr_parts: list[str] = []
            for page in reader.pages[:3]:
                for img_file in getattr(page, "images", []):
                    try:
                        with Image.open(io.BytesIO(img_file.data)) as pil_img:
                            t, im_meta = _ocr_pil_image(pil_img)
                            meta.update(im_meta)
                            if t:
                                ocr_parts.append(t)
                    except Exception:
                        continue
            ocr_text = "\n".join(ocr_parts).strip()
            return (ocr_text or combined)[:12000], "pdf_ocr", meta
        except Exception as exc:
            meta["pdf_error"] = str(exc)
            return "", "pdf_error", meta

    if ext == ".docx" or "wordprocessingml" in (content_type or "").lower():
        try:
            import docx

            doc = docx.Document(io.BytesIO(raw_bytes))
            parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_txt:
                        parts.append(row_txt)
            return "\n".join(parts)[:12000], "docx", meta
        except Exception as exc:
            meta["docx_error"] = str(exc)
            return "", "docx_error", meta

    if _is_image(file_name, content_type):
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                text, im_meta = _ocr_pil_image(img)
                meta.update(im_meta)
                return text[:12000], "image_ocr", meta
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            meta["image_error"] = str(exc)
            return "", "image_error", meta

    # Fallback: attempt UTF-8 decode if mostly printable text
    decoded = raw_bytes[:8000].decode("utf-8", errors="ignore")
    printable = sum(1 for ch in decoded if ch.isprintable() or ch in "\n\r\t")
    if decoded and (printable / len(decoded)) > 0.85:
        return decoded.strip(), "raw_text", meta
    return "", "binary", meta


def _count_medical_hits(text: str) -> int:
    lower = text.lower()
    hits = 0
    for kw in MEDICAL_KEYWORDS:
        if re.search(rf"\b{re.escape(kw)}\b", lower):
            hits += 1
    return hits


def _parse_malaria_lines(text: str) -> tuple[bool, bool, bool, bool, bool]:
    """Return (pf_pos, pv_pos, pf_neg, pv_neg, gen_neg) using negation-aware line scanning."""
    pf_pos = pv_pos = pf_neg = pv_neg = gen_neg = False
    segments = re.split(r"[\n;,]+", text)

    for seg in segments:
        s = seg.strip()
        if not s:
            continue
        low = s.lower()
        has_neg = bool(NEG_RE.search(low))
        has_pos = bool(POS_RE.search(low))

        is_pf_line = bool(re.search(r"falciparum|\bp\.?\s*f\b|\bpf\b", low))
        is_pv_line = bool(re.search(r"vivax|\bp\.?\s*v\b|\bpv\b", low))
        is_gen_line = bool(re.search(r"\b(malaria|plasmodium|mp|rdt|parasite)\b", low))

        if is_pf_line:
            if has_neg and not has_pos:
                pf_neg = True
            elif has_pos and not has_neg:
                pf_pos = True
            elif has_pos and has_neg:
                # e.g. "Pf Positive, Pv Negative" on same line — check local window around Pf
                m_pf = re.search(r"(falciparum|\bp\.?\s*f\b|\bpf\b).{0,24}", low)
                if m_pf and NEG_RE.search(m_pf.group(0)):
                    pf_neg = True
                elif m_pf and POS_RE.search(m_pf.group(0)):
                    pf_pos = True

        if is_pv_line:
            if has_neg and not has_pos:
                pv_neg = True
            elif has_pos and not has_neg:
                pv_pos = True
            elif has_pos and has_neg:
                m_pv = re.search(r"(vivax|\bp\.?\s*v\b|\bpv\b).{0,24}", low)
                if m_pv and NEG_RE.search(m_pv.group(0)):
                    pv_neg = True
                elif m_pv and POS_RE.search(m_pv.group(0)):
                    pv_pos = True

        if is_gen_line and has_neg and not has_pos:
            gen_neg = True

    return pf_pos, pv_pos, pf_neg, pv_neg, gen_neg


def _build_proposed_visits(
    extracted_species: str,
    risk_level: str,
    case: MalariaCase | None,
) -> list[dict[str, str]]:
    if risk_level in {"Invalid", "Unknown"}:
        return []
    today = date.today()
    village = case.village if case else "Village"
    block = case.block if case else "PHC"
    reporter = (case.reported_by if case else "") or "Village ASHA / ANM"
    village_loc = f"{village} SC / {block} PHC"
    fru_loc = f"{block} PHC / District Hospital (FRU)"

    if risk_level == "Critical":
        return [
            {
                "visit_type": "Urgent FRU / 108 Hospital Referral",
                "scheduled_date": today.isoformat(),
                "time_slot": "Immediate (STAT)",
                "facility_or_location": fru_loc,
                "assigned_to": "108 Ambulance & PHC MO",
                "notes": "Urgent stabilization and medical officer review for critical biomarker/danger sign.",
            }
        ]
    if extracted_species in {"P. falciparum", "Mixed"}:
        return [
            {
                "visit_type": "72-Hour Fever & Clearance Check",
                "scheduled_date": (today + timedelta(days=3)).isoformat(),
                "time_slot": "09:00 AM - 11:00 AM",
                "facility_or_location": village_loc,
                "assigned_to": reporter,
                "notes": "Check 72h fever resolution; escalate if symptoms persist.",
            },
            {
                "visit_type": "Week 1 PHC Microscopy Follow-Up",
                "scheduled_date": (today + timedelta(days=7)).isoformat(),
                "time_slot": "10:00 AM - 01:00 PM",
                "facility_or_location": f"{block} PHC",
                "assigned_to": "PHC Lab Tech / MO",
                "notes": "Confirm M2 slide parasite clearance.",
            },
        ]
    if extracted_species == "P. vivax":
        return [
            {
                "visit_type": "72-Hour Fever Check",
                "scheduled_date": (today + timedelta(days=3)).isoformat(),
                "time_slot": "09:00 AM - 11:00 AM",
                "facility_or_location": village_loc,
                "assigned_to": reporter,
                "notes": "Verify Chloroquine completion and early Primaquine tolerance.",
            },
            {
                "visit_type": "Day-14 Radical Cure Completion",
                "scheduled_date": (today + timedelta(days=14)).isoformat(),
                "time_slot": "10:00 AM - 12:00 PM",
                "facility_or_location": f"{block} PHC",
                "assigned_to": "PHC Medical Officer",
                "notes": "Confirm 14-day Primaquine radical cure.",
            },
        ]
    if extracted_species == "Negative":
        return [
            {
                "visit_type": "Fever Resolution Follow-Up",
                "scheduled_date": (today + timedelta(days=7)).isoformat(),
                "time_slot": "09:00 AM - 11:00 AM",
                "facility_or_location": village_loc,
                "assigned_to": reporter,
                "notes": "Confirm fever resolved or evaluate non-malaria causes.",
            }
        ]
    return []


def analyze_medical_document(
    file_name: str,
    content_type: str,
    raw_bytes: bytes,
    notes: str = "",
    report_type: str = "",
    case: MalariaCase | None = None,
) -> dict[str, Any]:
    """
    Extract real text from JPEG/PNG/PDF/DOCX/TXT and analyze strictly from the document + notes,
    grounded in malaria_report_kb/. Never guesses malaria positive from prior case history.
    """
    from app.rag_engine import retrieve_report_guidance

    file_text, method, meta = extract_document_text(file_name, content_type, raw_bytes)
    evidence_text = "\n".join(p for p in [file_text, notes.strip()] if p).strip()
    is_img = _is_image(file_name, content_type)
    medical_hits = _count_medical_hits(evidence_text)
    meaningful_words = re.findall(r"[a-zA-Z]{3,}", file_text)

    # 1. Medical Report Relevance Gate (reject non-medical photos / unreadable files honestly)
    if medical_hits == 0 and not notes.strip():
        if is_img:
            kb = retrieve_report_guidance("non-medical photo invalid report validation", top_k=1)
            cite = f" (Ref: {kb[0]['folder']}/{kb[0]['file']})" if kb else ""
            return {
                "is_valid_report": False,
                "extracted_text": file_text,
                "extraction_method": method,
                "engine_mode": "ICMR RAG Report Analyzer (OCR + KB)",
                "confidence_pct": 0,
                "extracted_species": "Not a Medical Report",
                "biomarkers": [],
                "red_flags": [],
                "risk_level": "Invalid",
                "recommended_state": "",
                "summary": (
                    "Not a valid medical/lab report — no readable laboratory or clinical findings were "
                    "detected in this image (it appears to be a non-medical photo). Please upload an actual "
                    f"lab report, RDT card, microscopy sheet, or prescription.{cite}"
                ),
                "proposed_visits": [],
                "kb_guidance": kb,
            }
        if len(meaningful_words) < 4:
            kb = retrieve_report_guidance("unreadable blurry handwritten scan", top_k=1)
            return {
                "is_valid_report": False,
                "extracted_text": file_text,
                "extraction_method": method,
                "engine_mode": "ICMR RAG Report Analyzer (OCR + KB)",
                "confidence_pct": 0,
                "extracted_species": "Unreadable / Needs Review",
                "biomarkers": [],
                "red_flags": [],
                "risk_level": "Unknown",
                "recommended_state": "",
                "summary": (
                    "Could not extract readable clinical text from this file. Saved to your folder without "
                    "guessing a diagnosis — add notes or upload a clearer report for AI analysis."
                ),
                "proposed_visits": [],
                "kb_guidance": kb,
            }
        kb = retrieve_report_guidance("non-medical document unrelated file", top_k=1)
        return {
            "is_valid_report": False,
            "extracted_text": file_text,
            "extraction_method": method,
            "engine_mode": "ICMR RAG Report Analyzer (OCR + KB)",
            "confidence_pct": 0,
            "extracted_species": "Not a Medical Report",
            "biomarkers": [],
            "red_flags": [],
            "risk_level": "Invalid",
            "recommended_state": "",
            "summary": (
                "This document does not appear to be a medical or malaria laboratory report. "
                "Stored in your folder without clinical diagnosis."
            ),
            "proposed_visits": [],
            "kb_guidance": kb,
        }

    # 2. Negation-Aware Line-by-Line Malaria Extraction
    pf_pos, pv_pos, pf_neg, pv_neg, gen_neg = _parse_malaria_lines(evidence_text)

    if pf_pos and pv_pos:
        extracted_species = "Mixed"
    elif pf_pos:
        extracted_species = "P. falciparum"
    elif pv_pos:
        extracted_species = "P. vivax"
    elif pf_neg or pv_neg or gen_neg:
        extracted_species = "Negative"
    else:
        extracted_species = "Non-Malaria Medical Report"

    # 3. Biomarker Extraction (strictly from evidence_text, never from case defaults)
    lower = evidence_text.lower()
    biomarkers: list[str] = []
    red_flags: list[str] = []

    hb_match = re.search(r"\b(?:hb|hemoglobin|haemoglobin)\b[^0-9]{0,10}(\d+(?:\.\d+)?)", lower)
    hb_val: float | None = None
    if hb_match:
        hb_val = float(hb_match.group(1))
        biomarkers.append(f"Hemoglobin: {hb_val} g/dL")
        if hb_val < 7.0:
            red_flags.append(f"Severe Anemia (Hb {hb_val} g/dL < 7.0)")

    plt_match = re.search(r"\b(?:platelet|platelets|plt)\b[^0-9]{0,10}(\d+(?:[.,]\d+)?)\s*(k|thousand|lakh|lakhs)?", lower)
    plt_val: float | None = None
    if plt_match:
        raw_num = float(plt_match.group(1).replace(",", ""))
        unit = (plt_match.group(2) or "").lower()
        if unit == "k" or unit == "thousand":
            plt_val = raw_num * 1000.0
        elif unit.startswith("lakh"):
            plt_val = raw_num * 100000.0
        elif raw_num < 1000:
            plt_val = raw_num * 1000.0
        else:
            plt_val = raw_num
        biomarkers.append(f"Platelets: {int(plt_val):,}/µL")
        if plt_val < 50000:
            red_flags.append(f"Severe Thrombocytopenia (Platelets {int(plt_val):,}/µL < 50,000)")

    if re.search(r"g6pd[^a-z0-9]{0,10}(?:deficien|low|abnormal)", lower):
        biomarkers.append("G6PD: Deficient")
        red_flags.append("G6PD Deficiency — Primaquine strictly contraindicated")
    elif re.search(r"g6pd[^a-z0-9]{0,10}(?:normal|sufficient|negative)", lower):
        biomarkers.append("G6PD: Normal")

    bili_match = re.search(r"\b(?:total\s+)?bilirubin\b[^0-9]{0,10}(\d+(?:\.\d+)?)", lower)
    if bili_match:
        bili = float(bili_match.group(1))
        biomarkers.append(f"Total Bilirubin: {bili} mg/dL")
        if bili > 3.0:
            red_flags.append(f"Hyperbilirubinemia / Jaundice (Bilirubin {bili} mg/dL > 3.0)")

    creat_match = re.search(r"\bcreatinine\b[^0-9]{0,10}(\d+(?:\.\d+)?)", lower)
    if creat_match:
        creat = float(creat_match.group(1))
        biomarkers.append(f"Creatinine: {creat} mg/dL")
        if creat > 3.0:
            red_flags.append(f"Acute Kidney Injury risk (Creatinine {creat} mg/dL > 3.0)")

    grade_match = re.search(r"(\+[1-4]|[1-4]\+)", lower)
    if grade_match and extracted_species in {"P. falciparum", "P. vivax", "Mixed"}:
        biomarkers.append(f"Parasite Density: {grade_match.group(1)}")
        if "+4" in grade_match.group(1) or "4+" in grade_match.group(1):
            red_flags.append("High Parasite Load / Hyperparasitemia")

    if any(k in lower for k in ["hyperparasitemia", "convulsion", "altered sensorium", "coma"]):
        red_flags.append("Severe Danger Signs documented in report")

    # 4. Risk Level & Recommended State
    if (
        (hb_val is not None and hb_val < 7.0)
        or (plt_val is not None and plt_val < 50000)
        or any("Severe" in rf or "Hyperparasitemia" in rf or "Acute Kidney" in rf or "Jaundice" in rf for rf in red_flags)
    ):
        risk_level = "Critical"
        recommended_state = "Referred" if extracted_species in {"P. falciparum", "P. vivax", "Mixed"} else ""
    elif extracted_species in {"P. falciparum", "Mixed"} or bool(red_flags):
        risk_level = "High"
        recommended_state = "Under Treatment"
    elif extracted_species == "P. vivax" or (hb_val is not None and hb_val < 10.0):
        risk_level = "Moderate"
        recommended_state = "Under Treatment" if extracted_species == "P. vivax" else ""
    elif extracted_species == "Negative":
        risk_level = "Low"
        recommended_state = "Cured"
    else:
        risk_level = "Low"
        recommended_state = ""

    # 5. Grounded KB Guidance from malaria_report_kb/
    kb_query = f"{extracted_species} {' '.join(biomarkers)} {' '.join(red_flags)} {report_type}".strip()
    kb = retrieve_report_guidance(kb_query, top_k=2)
    kb_cite = f" [KB: {kb[0]['folder']}/{kb[0]['file']}]" if kb else ""
    kb_tip = kb[0]["snippet"].splitlines()[0][:180] if kb else ""

    bio_str = ", ".join(biomarkers) if biomarkers else "No quantitative biomarkers extracted"
    if extracted_species == "Negative":
        summary = (
            f"Malaria test result: NEGATIVE (no parasites detected in this report). "
            f"Findings: {bio_str}. Do not start antimalarials without positive confirmation.{kb_cite}"
        )
    elif extracted_species == "Non-Malaria Medical Report":
        summary = (
            f"Medical document analyzed ({bio_str}). No malaria parasite test result found in this document."
            + (f" Red flags: {'; '.join(red_flags)}." if red_flags else "")
            + (f" Guidance: {kb_tip}" if kb_tip else "")
            + kb_cite
        )
    else:
        summary = (
            f"Detected {extracted_species} | Risk: {risk_level}. "
            + (f"Biomarkers: {bio_str}. " if biomarkers else "")
            + (f"Red Flags: {'; '.join(red_flags)}. " if red_flags else "No critical red flags detected. ")
            + (f"Guidance: {kb_tip}" if kb_tip else "")
            + kb_cite
        )

    confidence = 94 if (pf_pos or pv_pos or pf_neg or pv_neg or gen_neg) else 82
    proposed_visits = _build_proposed_visits(extracted_species, risk_level, case)

    return {
        "is_valid_report": True,
        "extracted_text": file_text,
        "extraction_method": method,
        "engine_mode": "ICMR RAG Report Analyzer (OCR/PDF + KB)",
        "confidence_pct": confidence,
        "extracted_species": extracted_species,
        "biomarkers": biomarkers,
        "red_flags": red_flags,
        "risk_level": risk_level,
        "recommended_state": recommended_state,
        "summary": summary.strip(),
        "proposed_visits": proposed_visits,
        "kb_guidance": kb,
    }
