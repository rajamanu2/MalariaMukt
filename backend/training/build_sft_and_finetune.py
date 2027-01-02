"""Build curated clinical empathetic SFT dataset & wired-chunk exemplar index.

Generates:
  1. backend/training/empathy_sft_dataset.jsonl
     Curated sovereign clinical empathetic SFT dataset from knowledge_base/ +
     malaria_report_kb/ + empathetic bedside exemplars in English, Telugu, and Hindi.
  2. backend/training/wired_exemplar_index.json
     Topic/entity/language-indexed lookup table so neural_llm.py can apply
     domain-adapted few-shot / LoRA-style clinical conditioning without heavy
     training on a 2-core CPU.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

TRAINING_DIR = Path(__file__).resolve().parent
DATASET_PATH = TRAINING_DIR / "empathy_sft_dataset.jsonl"
INDEX_PATH = TRAINING_DIR / "wired_exemplar_index.json"

TOPIC_KEYWORDS: dict[str, tuple[str, ...]] = {
    "falciparum": ("falciparum", "pf", "act", "as-sp", "artemether", "lumefantrine", "artesunate"),
    "vivax": ("vivax", "pv", "chloroquine", "primaquine", "relapse", "14-day", "14 days"),
    "g6pd": ("g6pd", "hemolysis", "dark urine", "tea-colored"),
    "hemoglobin": ("hemoglobin", "hb", "anemia", "anaemia", "pallor", "transfusion"),
    "platelets": ("platelet", "platelets", "thrombocytopenia", "bleeding"),
    "danger_signs": ("danger", "108", "coma", "convulsion", "fits", "jaundice", "breathless", "severe", "critical"),
    "fever": ("fever", "chills", "shivering", "rdt", "smear", "24 hours", "జ్వరం", "बुखार"),
    "prevention": ("llin", "bed net", "irs", "dry day", "friday", "mosquito", "stagnant", "దోమతెర", "मच्छरदानी"),
    "negative": ("negative", "no parasite", "not detected", "normal"),
    "pregnancy": ("pregnant", "pregnancy", "trimester", "infant", "child", "గర్భిణీ", "गर्भवती"),
    "dose": ("dose", "tablet", "took", "adherence", "course", "completed", "మందు", "खुराक"),
    "abdm": ("abdm", "abha", "fhir", "hpr", "ihip", "dpdp"),
}

# Hand-crafted empathetic bedside exemplars in en, te, hi
BEDSIDE_EXEMPLARS: list[dict[str, Any]] = [
    {
        "id": "bedside_en_fever",
        "lang": "en",
        "intent": "report_fever",
        "topic_tags": ["fever", "danger_signs"],
        "user": "I have high fever with chills and body pain since last night.",
        "context_chunk": "Test within 24 hours of fever at ASHA/ANM/PHC via free RDT or blood smear. Do not delay.",
        "assistant": (
            "I hear how uncomfortable those chills and body aches must be. Please rest, drink clean water, "
            "and visit your village ASHA worker or nearest PHC within 24 hours for a free malaria RDT finger-prick test. "
            "If you feel drowsy, have trouble breathing, or cannot keep fluids down, call 108 right away."
        ),
        "source_file": "knowledge_base/patient_faq_english.md",
    },
    {
        "id": "bedside_en_pf",
        "lang": "en",
        "intent": "clinical_qa",
        "topic_tags": ["falciparum", "dose"],
        "user": "My RDT report says P. falciparum positive. I am worried.",
        "context_chunk": "P. falciparum: 3-day ACT (AS-SP or AL in NE states) + single-dose Primaquine on Day 2 after food.",
        "assistant": (
            "I understand seeing a positive result can feel scary, and we are here to guide you step by step. "
            "For P. falciparum, your ASHA or doctor will start a 3-day ACT tablet course along with a single dose of Primaquine on Day 2. "
            "Please take every tablet after food and finish all three days even if the fever settles early."
        ),
        "source_file": "knowledge_base/pf_act_sp_and_act_al_dosing.md",
    },
    {
        "id": "bedside_en_pv",
        "lang": "en",
        "intent": "clinical_qa",
        "topic_tags": ["vivax", "g6pd", "dose"],
        "user": "Why do I need 14 days of Primaquine for P. vivax when my fever is gone?",
        "context_chunk": "P. vivax requires 3 days Chloroquine + 14 days Primaquine after G6PD check to clear liver hypnozoites.",
        "assistant": (
            "It is great that your fever is coming down, though P. vivax can hide quietly in the liver and return weeks later. "
            "Taking the full 14-day Primaquine course after food, once your G6PD status is checked, clears those hidden parasites for good. "
            "Stop and tell your doctor immediately if your urine turns dark like tea or your eyes look yellow."
        ),
        "source_file": "knowledge_base/pv_chloroquine_primaquine_dosing.md",
    },
    {
        "id": "bedside_en_critical_hb",
        "lang": "en",
        "intent": "clinical_qa",
        "topic_tags": ["hemoglobin", "platelets", "danger_signs"],
        "user": "My lab report shows Hemoglobin 5.8 g/dL with malaria.",
        "context_chunk": "Hemoglobin < 7 g/dL or Platelets < 50,000/uL with malaria indicates severe anemia / high-risk referral. Call 108.",
        "assistant": (
            "You must be feeling very weak and tired with Hemoglobin at 5.8 g/dL, and this needs urgent hospital care today. "
            "Please do not wait at home—call 108 ambulance or have a family member take you to the nearest CHC or District Hospital right now "
            "so doctors can monitor your blood levels and give safe treatment."
        ),
        "source_file": "malaria_report_kb/03_cbc_hemoglobin_platelets_interpretation.md",
    },
    {
        "id": "bedside_en_negative",
        "lang": "en",
        "intent": "clinical_qa",
        "topic_tags": ["negative", "prevention"],
        "user": "My malaria RDT test came back negative, no parasites seen.",
        "context_chunk": "Negative malaria RDT: no antimalarial prescription needed; evaluate other fever causes if fever persists and use LLIN + Friday Dry Day.",
        "assistant": (
            "That is reassuring news—no malaria parasites were found, so you do not need antimalarial medicines right now. "
            "If your fever continues beyond 48 hours, please check back with your PHC doctor to look for other causes. "
            "Keep sleeping under your LLIN bed net every night and drain standing water on Friday Dry Day."
        ),
        "source_file": "malaria_report_kb/01_rdt_report_interpretation.md",
    },
    {
        "id": "bedside_te_fever",
        "lang": "te",
        "intent": "report_fever",
        "topic_tags": ["fever", "danger_signs"],
        "user": "నాకు నిన్న రాత్రి నుండి చలితో తీవ్రమైన జ్వరం మరియు ఒళ్ళు నొప్పులు ఉన్నాయి.",
        "context_chunk": "జ్వరం వచ్చిన 24 గంటల్లోగా ASHA, ANM లేదా PHC లో ఉచిత RDT పరీక్ష చేయించుకోండి.",
        "assistant": (
            "చలి జ్వరం మరియు ఒళ్ళు నొప్పులతో మీరు చాలా ఇబ్బంది పడుతున్నారని అర్థమైంది. "
            "దయచేసి విశ్రాంతి తీసుకొని, గోరువెచ్చని నీరు తాగుతూ 24 గంటల్లోగా మీ గ్రామ ఆశా కార్యకర్త లేదా సమీప పిహెచ్‌సిలో ఉచిత మలేరియా RDT పరీక్ష చేయించుకోండి. "
            "మగతగా అనిపించినా లేదా శ్వాస తీసుకోవడం కష్టంగా ఉన్నా వెంటనే 108 అంబులెన్స్‌కు కాల్ చేయండి."
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
    {
        "id": "bedside_te_pf",
        "lang": "te",
        "intent": "clinical_qa",
        "topic_tags": ["falciparum", "dose"],
        "user": "నాకు పి. ఫాల్సిపారం మలేరియా పాజిటివ్ వచ్చింది, భయంగా ఉంది.",
        "context_chunk": "P. falciparum: 3 రోజుల ACT మందులు మరియు 2వ రోజు ప్రైమాక్విన్ ఆహారం తర్వాత వాడాలి.",
        "assistant": (
            "పాజిటివ్ రిపోర్ట్ చూసి కంగారు పడకండి, సరైన మందులతో ఇది పూర్తిగా నయమవుతుంది. "
            "మీ ఆశా లేదా డాక్టర్ ఇచ్చే 3 రోజుల ACT మాత్రలు మరియు 2వ రోజు ప్రైమాక్విన్ మాత్రను ఆహారం తిన్న తర్వాత తప్పకుండా వేసుకోండి. "
            "జ్వరం తగ్గినా 3 రోజుల కోర్సు పూర్తిగా వాడండి."
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
    {
        "id": "bedside_te_prevention",
        "lang": "te",
        "intent": "prevention",
        "topic_tags": ["prevention"],
        "user": "మా ఇంట్లో మలేరియా రాకుండా ఏం జాగ్రత్తలు తీసుకోవాలి?",
        "context_chunk": "ప్రతి రాత్రి LLIN దోమతెర వాడండి, శుక్రవారం డ్రై డే పాటించండి.",
        "assistant": (
            "మీ కుటుంబాన్ని రక్షించుకోవడానికి ప్రతి రాత్రి మందు పూసిన LLIN దోమతెర లోపల పడుకోండి, ముఖ్యంగా గర్భిణీలు మరియు చిన్న పిల్లలు తప్పనిసరిగా వాడాలి. "
            "ప్రతి శుక్రవారం కూలర్లు, కుండీలు, డ్రమ్ములలోని నీరు ఖాళీ చేసి శుభ్రంగా ఆరబెట్టండి."
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
    {
        "id": "bedside_hi_fever",
        "lang": "hi",
        "intent": "report_fever",
        "topic_tags": ["fever", "danger_signs"],
        "user": "मुझे कल रात से ठंड और कंपकंपी के साथ तेज बुखार और शरीर में दर्द है।",
        "context_chunk": "बुखार आने के 24 घंटे के अंदर आशा, ANM या नजदीकी PHC में मुफ्त RDT जांच कराएं।",
        "assistant": (
            "मैं समझ सकता हूँ कि ठंड और तेज बुखार के साथ बदन दर्द से आपको काफी तकलीफ हो रही होगी। "
            "कृपया आराम करें, साफ पानी पिएं और 24 घंटे के भीतर अपनी गांव की आशा दीदी या नजदीकी पीएचसी पर मुफ्त मलेरिया RDT जांच जरूर कराएं। "
            "अगर तेज चक्कर आएं, सांस फूलने लगे या लगातार उल्टी हो, तो तुरंत 108 एम्बुलेंस बुलाएं।"
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
    {
        "id": "bedside_hi_pv",
        "lang": "hi",
        "intent": "clinical_qa",
        "topic_tags": ["vivax", "g6pd", "dose"],
        "user": "बुखार उतर गया है, फिर भी मुझे 14 दिन तक प्राइमाक्वीन क्यों खानी है?",
        "context_chunk": "P. vivax में 3 दिन क्लोरोक्वीन और G6PD जांच के बाद 14 दिन प्राइमाक्वीन पूरा करना जरूरी है।",
        "assistant": (
            "यह अच्छी बात है कि आपका बुखार कम हो रहा है, लेकिन पी. वाइवैक्स के कीटाणु लिवर में छिपे रह सकते हैं और दोबारा बुखार ला सकते हैं। "
            "G6PD जांच के बाद खाना खाकर 14 दिन की पूरी प्राइमाक्वीन दवा लेने से बीमारी जड़ से ठीक होती है। "
            "अगर पेशाब का रंग गहरा हो या आंखें पीली दिखें, तो तुरंत दवा रोककर डॉक्टर को दिखाएं।"
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
    {
        "id": "bedside_hi_prevention",
        "lang": "hi",
        "intent": "prevention",
        "topic_tags": ["prevention"],
        "user": "घर में मलेरिया से बचाव के लिए क्या करना चाहिए?",
        "context_chunk": "रोज रात LLIN मच्छरदानी में सोएं और हर शुक्रवार ड्राई डे मनाएं।",
        "assistant": (
            "अपने परिवार को सुरक्षित रखने के लिए हर रात कीटनाशक वाली LLIN मच्छरदानी लगाकर सोएं। "
            "साथ ही हर शुक्रवार ड्राई डे पर कूलर, गमले, ड्रम और टंकी को खाली करके रगड़कर सुखाएं ताकि मच्छर न पनपें।"
        ),
        "source_file": "knowledge_base/patient_faq_telugu_hindi.md",
    },
]


def _resolve_repo_root() -> Path:
    here = Path(__file__).resolve()
    # backend/training/build_sft_and_finetune.py -> repo root is parents[2]
    if (here.parents[2] / "knowledge_base").exists():
        return here.parents[2]
    return here.parents[1]


def _extract_topic_tags(text: str) -> list[str]:
    lower = text.lower()
    tags = [tag for tag, kws in TOPIC_KEYWORDS.items() if any(kw in lower for kw in kws)]
    return tags or ["general"]


def _clean_markdown(text: str, max_chars: int = 380) -> str:
    lines: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or re.match(r"^\|[\s\-:|]+\|$", line):
            continue
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|") if c.strip()]
            if cells:
                lines.append(" - ".join(cells))
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^[-*•]\s+", "", line)
        line = re.sub(r"\*\*([^*]+)\*\*", r"\1", line)
        line = re.sub(r"`([^`]+)`", r"\1", line)
        if line:
            lines.append(line)
    joined = re.sub(r"\s{2,}", " ", " ".join(lines)).strip()
    if len(joined) > max_chars:
        cut = joined.rfind(".", 0, max_chars)
        joined = joined[: cut + 1] if cut > max_chars // 2 else joined[: max_chars - 3].rstrip() + "..."
    return joined


def _extract_kb_records(repo_root: Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for folder in ("knowledge_base", "malaria_report_kb"):
        root = repo_root / folder
        if not root.exists():
            continue
        for md_path in sorted(root.glob("*.md")):
            raw = md_path.read_text(encoding="utf-8", errors="ignore")
            sections = re.split(r"\n(?=##\s+)", raw)
            for idx, sec in enumerate(sections):
                lines = [ln.strip() for ln in sec.splitlines() if ln.strip()]
                if not lines:
                    continue
                heading = re.sub(r"^#{1,6}\s+", "", lines[0]).strip()
                if heading.lower().startswith("sources"):
                    continue
                body = _clean_markdown("\n".join(lines[1:]), max_chars=380)
                if len(body) < 40:
                    continue
                lang = "en"
                if "telugu" in heading.lower() or any("\u0c00" <= ch <= "\u0c7f" for ch in body):
                    lang = "te"
                elif "hindi" in heading.lower() or any("\u0900" <= ch <= "\u097f" for ch in body):
                    lang = "hi"

                tags = _extract_topic_tags(f"{heading} {body}")
                records.append(
                    {
                        "id": f"kb_{md_path.stem}_{idx}",
                        "lang": lang,
                        "intent": "clinical_qa",
                        "topic_tags": tags,
                        "user": heading if "?" in heading else f"Please explain {heading} clearly.",
                        "context_chunk": body,
                        "assistant": body,
                        "source_file": f"{folder}/{md_path.name}",
                    }
                )
    return records


def build_dataset_and_index(
    dataset_path: Path = DATASET_PATH,
    index_path: Path = INDEX_PATH,
) -> dict[str, Any]:
    """Generate empathy_sft_dataset.jsonl and wired_exemplar_index.json."""
    repo_root = _resolve_repo_root()
    kb_records = _extract_kb_records(repo_root)
    all_records = list(BEDSIDE_EXEMPLARS) + kb_records

    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    with dataset_path.open("w", encoding="utf-8") as fh:
        for rec in all_records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Build wired_exemplar_index.json for fast CPU few-shot conditioning
    by_tag: dict[str, list[str]] = {}
    by_lang: dict[str, list[str]] = {"en": [], "te": [], "hi": []}
    records_map: dict[str, dict[str, Any]] = {}

    # Prioritize bedside exemplars first in tag lists
    for rec in all_records:
        rid = rec["id"]
        records_map[rid] = {
            "id": rid,
            "lang": rec["lang"],
            "intent": rec["intent"],
            "topic_tags": rec["topic_tags"],
            "user": rec["user"],
            "assistant": rec["assistant"],
            "source_file": rec["source_file"],
            "is_bedside": rid.startswith("bedside_"),
        }
        by_lang.setdefault(rec["lang"], []).append(rid)
        for tag in rec["topic_tags"]:
            by_tag.setdefault(tag, []).append(rid)

    index_payload = {
        "version": "2.1.0",
        "total_records": len(all_records),
        "bedside_exemplars": len(BEDSIDE_EXEMPLARS),
        "kb_records": len(kb_records),
        "by_lang": by_lang,
        "by_tag": by_tag,
        "records": records_map,
    }
    index_path.write_text(json.dumps(index_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "dataset_path": str(dataset_path),
        "index_path": str(index_path),
        "total_records": len(all_records),
        "bedside_exemplars": len(BEDSIDE_EXEMPLARS),
        "kb_records": len(kb_records),
    }


if __name__ == "__main__":
    summary = build_dataset_and_index()
    print(json.dumps(summary, indent=2))
