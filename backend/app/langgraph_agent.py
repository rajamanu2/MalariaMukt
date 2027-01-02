"""6-node LangGraph StateGraph orchestrating sovereign zero-API-key clinical RAG & voice commands."""

from __future__ import annotations

import os
import re
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.bhashini_service import humanize_text_for_speech
from app.embeddings_store import SovereignEmbeddingIndex
from app.models import CitizenDocument, FollowUpLog, MalariaCase
from app.nlp_chunker import SemanticChunk, normalize_clinical_text
from app.report_analyzer import analyze_medical_document


class AgentState(TypedDict, total=False):
    # Inputs
    query: str
    top_k: int
    abha_id: str | None
    patient_name: str | None
    doc_id: int | None
    lang_code: str
    role: str
    current_screen: str
    disease: str | None
    history: list[dict[str, Any]] | None

    # Runtime dependencies (passed via state)
    db: Any
    index: Any
    patient_chunks: list[SemanticChunk]
    patient_snapshot: str | None
    live_stats: dict[str, Any]

    # Node outputs
    intent: str
    client_action: dict[str, Any] | None
    db_action_result: str
    doc_analysis: dict[str, Any] | None
    active_case_info: dict[str, Any] | None

    hybrid_hits: list[tuple[SemanticChunk, float]]
    hop_trace: list[dict[str, Any]]
    graph_edges: dict[str, int]
    linked_topics: list[str]

    risk_metrics: dict[str, Any]
    prescription: dict[str, Any]
    what_should_be_done: list[str]

    answer: str
    spoken_text: str
    sources: list[dict[str, Any]]
    nodes_executed: list[str]


def _strip_ai_slop(text: str) -> str:
    """Remove raw markdown, bullet dumps, file paths, and robotic AI disclaimers."""
    if not text:
        return ""
    cleaned_lines: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if re.match(r"^\|[\s\-:|]+\|$", line):
            continue
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|") if c.strip()]
            if cells:
                cleaned_lines.append(", ".join(cells))
            continue
        line = re.sub(r"^#{1,6}\s+", "", line)
        line = re.sub(r"^[-*•]\s+", "", line)
        line = re.sub(r"^\d+\.\s+", "", line)
        line = line.replace("**", "").replace("__", "")
        line = re.sub(r"\*([^*\n]+)\*", r"\1", line)
        line = re.sub(r"`[^`]*\.(?:md|txt|py|json)`", "", line)
        line = line.replace("`", "")
        line = re.sub(r"\[KB:[^\]]*\]", "", line, flags=re.IGNORECASE)
        line = re.sub(
            r"\b(?:IMG_)?[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}(?:\.[A-Za-z0-9]{1,5})?\b",
            "",
            line,
        )
        line = re.sub(r"\bIMG_[0-9a-fA-F]{6,}(?:-[0-9a-fA-F]+)*(?:\.[A-Za-z0-9]{1,5})?\b", "", line)
        line = re.sub(r"\(\s*\)", "", line)
        line = re.sub(r"\bFile\s*[:.]\s*(?=[A-Z]|$)", "", line)
        line = re.sub(r"\?{3,}", "", line)
        # Remove robotic disclaimers
        line = re.sub(
            r"\b(?:as an ai(?: assistant| language model)?|based on the (?:context|information) provided|according to the provided context|i am an ai(?: assistant)?)\b[:,]?\s*",
            "",
            line,
            flags=re.IGNORECASE,
        ).strip()
        if line:
            cleaned_lines.append(line)
    out = " ".join(cleaned_lines)
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out


def _clean_chunk_for_prose(text: str, max_chars: int = 380) -> str:
    """Strip raw markdown headers, pipes, and file paths to produce clean clinical prose."""
    cleaned = _strip_ai_slop(text)
    if len(cleaned) > max_chars:
        cut = cleaned.rfind(".", 0, max_chars)
        if cut > max_chars // 2:
            cleaned = cleaned[: cut + 1]
        else:
            cleaned = cleaned[: max_chars - 3].rstrip() + "..."
    return cleaned


def compute_clinical_metrics_and_rx(
    *,
    query: str,
    intent: str,
    doc_analysis: dict[str, Any] | None = None,
    active_case: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    """
    Compute deterministic ICMR `risk_metrics`, `prescription`, and `what_should_be_done`.
    CRITICAL RULE: `prescription["applicable"]` MUST be False for negative tests,
    non-medical uploads, greetings, navigation commands, and general prevention queries.
    """
    q_norm = normalize_clinical_text(query).lower()

    # 1. Non-clinical / Navigation / Greeting / Friend Chat / Prevention intents -> no prescription
    if intent in {
        "greeting",
        "barge_in",
        "friend_thanks",
        "friend_better",
        "friend_worried",
        "friend_diet",
        "navigation",
        "theme_toggle",
        "language_switch",
        "helpline",
        "prevention",
    }:
        risk_metrics = {
            "risk_level": "Low",
            "species_status": "Not Applicable",
            "urgency": "Routine",
            "biomarkers": [],
            "red_flags": [],
        }
        prescription = {
            "applicable": False,
            "regimen": "",
            "dosage_summary": "",
            "safety_checks": [],
            "next_steps": (
                [
                    "Use LLIN bed nets nightly, eliminate stagnant water every Friday (Friday Dry Day), "
                    "and support fortnightly house-to-house active surveillance per the 26 September 2025 NCVBDC advisory."
                ]
                if intent == "prevention"
                else []
            ),
        }
        what_to_do = prescription["next_steps"] or ["Follow on-screen guidance or ask a clinical question."]
        return risk_metrics, prescription, what_to_do

    # 2. If analyzing a specific uploaded document
    if doc_analysis is not None:
        is_valid = bool(doc_analysis.get("is_valid_report", True))
        species = doc_analysis.get("extracted_species", "Unknown")
        risk = doc_analysis.get("risk_level", "Low")
        biomarkers = list(doc_analysis.get("biomarkers") or [])
        red_flags = list(doc_analysis.get("red_flags") or [])

        if not is_valid or species in {"Not a Medical Report", "Unreadable / Needs Review"}:
            return (
                {
                    "risk_level": "Invalid" if not is_valid else "Unknown",
                    "species_status": species,
                    "urgency": "Routine",
                    "biomarkers": [],
                    "red_flags": [],
                },
                {
                    "applicable": False,
                    "regimen": "",
                    "dosage_summary": "",
                    "safety_checks": ["Non-medical or unreadable upload: no clinical prescription generated."],
                    "next_steps": ["Upload a clear lab report or RDT photo for ICMR analysis."],
                },
                ["Upload a clear medical lab report or RDT photo if clinical screening is needed."],
            )

        if species == "Negative":
            return (
                {
                    "risk_level": risk if risk in {"Low", "Moderate", "High", "Critical"} else "Low",
                    "species_status": "Negative",
                    "urgency": "Routine",
                    "biomarkers": biomarkers,
                    "red_flags": red_flags,
                },
                {
                    "applicable": False,
                    "regimen": "",
                    "dosage_summary": "",
                    "safety_checks": [
                        "Parasitological test is NEGATIVE — presumptive antimalarials are contraindicated per ICMR EDCT policy."
                    ],
                    "next_steps": [
                        "Maintain hydration and monitor temperature for 48-72 hours.",
                        "Consult PHC Medical Officer to evaluate non-malarial fever causes if fever persists.",
                    ],
                },
                [
                    "Do not take antimalarial medicines without a positive test.",
                    "Stay hydrated and consult a doctor if fever continues beyond 48 hours.",
                ],
            )

        if species == "Non-Malaria Medical Report":
            urgency = "Emergency" if risk == "Critical" else ("Urgent" if risk == "High" else "Routine")
            steps = (
                ["Seek immediate PHC/FRU medical evaluation for critical biomarker findings."]
                if risk in {"Critical", "High"}
                else ["Share this report with your PHC Medical Officer during routine review."]
            )
            return (
                {
                    "risk_level": risk,
                    "species_status": "Non-Malaria Medical Report",
                    "urgency": urgency,
                    "biomarkers": biomarkers,
                    "red_flags": red_flags,
                },
                {
                    "applicable": False,
                    "regimen": "",
                    "dosage_summary": "",
                    "safety_checks": ["No malaria parasite detected; antimalarial regimen not applicable."],
                    "next_steps": steps,
                },
                steps,
            )

        # Positive malaria document (P. falciparum, P. vivax, Mixed)
        return _build_positive_malaria_metrics_rx(species, risk, biomarkers, red_flags)

    # 3. Query-driven clinical assessment (no specific doc_id)
    mentions_negative = bool(
        re.search(r"\b(negative|no parasite|not detected|ruled out|non[- ]?reactive)\b", q_norm)
    )
    mentions_non_medical = bool(re.search(r"\b(parrot|selfie|unrelated|non[- ]?medical)\b", q_norm))
    if mentions_negative or mentions_non_medical:
        return (
            {
                "risk_level": "Low",
                "species_status": "Negative" if mentions_negative else "Not Applicable",
                "urgency": "Routine",
                "biomarkers": [],
                "red_flags": [],
            },
            {
                "applicable": False,
                "regimen": "",
                "dosage_summary": "",
                "safety_checks": ["No positive malaria diagnosis — antimalarials are not indicated."],
                "next_steps": ["Monitor symptoms and consult PHC if fever persists."],
            },
            ["No antimalarials needed for a negative test. Stay hydrated and monitor fever."],
        )

    # Check if query asks about a specific species, biomarker, or treatment
    has_pf = "falciparum" in q_norm
    has_pv = "vivax" in q_norm
    has_mixed = "mixed" in q_norm
    has_severe = any(k in q_norm for k in ("severe", "critical", "coma", "convulsion", "hyperparasitemia"))
    asks_treatment = any(
        k in q_norm
        for k in (
            "treat", "regimen", "medicine", "drug", "dosage", "dose", "artesunate",
            "chloroquine", "primaquine", "act", "assp", "quinine", "rx", "prescri",
        )
    )

    biomarkers: list[str] = []
    red_flags: list[str] = []
    hb_m = re.search(r"\b(?:hb|hemoglobin)\b[^0-9]{0,8}(\d+(?:\.\d+)?)", q_norm)
    if hb_m:
        hb = float(hb_m.group(1))
        biomarkers.append(f"Hemoglobin: {hb} g/dL")
        if hb < 7.0:
            red_flags.append(f"Severe Anemia (Hb {hb} g/dL < 7.0)")
            has_severe = True

    plt_m = re.search(r"\b(?:plt|platelets?)\b[^0-9]{0,8}(\d+(?:\.\d+)?)\s*(k)?", q_norm)
    if plt_m:
        val = float(plt_m.group(1)) * (1000.0 if plt_m.group(2) or float(plt_m.group(1)) < 1000 else 1.0)
        biomarkers.append(f"Platelets: {int(val):,}/µL")
        if val < 50000:
            red_flags.append(f"Severe Thrombocytopenia (Platelets {int(val):,}/µL < 50,000)")
            has_severe = True

    if "g6pd" in q_norm and any(k in q_norm for k in ("deficien", "low", "positive")):
        biomarkers.append("G6PD: Deficient")
        red_flags.append("G6PD Deficiency — Primaquine contraindicated")

    # Determine species from query or active case if user asks about their treatment
    species = ""
    if has_mixed or (has_pf and has_pv):
        species = "Mixed"
    elif has_pf:
        species = "P. falciparum"
    elif has_pv:
        species = "P. vivax"
    elif has_severe:
        species = "Severe Malaria"
    elif active_case and active_case.get("species") in {"P. falciparum", "P. vivax", "Mixed"} and (
        asks_treatment or intent in {"patient_summary", "report_fever"}
    ):
        species = active_case["species"]

    if species and (asks_treatment or has_pf or has_pv or has_mixed or has_severe):
        risk = "Critical" if has_severe else ("High" if species in {"P. falciparum", "Mixed"} or red_flags else "Moderate")
        return _build_positive_malaria_metrics_rx(species, risk, biomarkers, red_flags)

    # Fever report without confirmed species yet -> triage, no Rx
    if intent == "report_fever":
        return (
            {
                "risk_level": "Moderate",
                "species_status": active_case.get("species", "Suspected") if active_case else "Suspected",
                "urgency": "Urgent",
                "biomarkers": biomarkers,
                "red_flags": red_flags,
            },
            {
                "applicable": False,
                "regimen": "",
                "dosage_summary": "",
                "safety_checks": ["Confirm via RDT or blood smear before starting or changing antimalarials."],
                "next_steps": [
                    "Get a bivalent RDT / blood slide test at your nearest ASHA or PHC within 24 hours.",
                    "Call 104/108 immediately if danger signs (fits, severe weakness, jaundice) appear.",
                ],
            },
            [
                "Get an RDT or blood smear test within 24 hours.",
                "Stay hydrated and seek urgent care if danger signs develop.",
            ],
        )

    # General informational query (FHIR, HPR, ABDM, IHIP, stats, etc.)
    return (
        {
            "risk_level": "Low",
            "species_status": active_case.get("species", "Not Applicable") if active_case else "Not Applicable",
            "urgency": "Routine",
            "biomarkers": biomarkers,
            "red_flags": red_flags,
        },
        {
            "applicable": False,
            "regimen": "",
            "dosage_summary": "",
            "safety_checks": [],
            "next_steps": [],
        },
        ["Review the grounded clinical and ABDM/IHIP guidance provided."],
    )


def _build_positive_malaria_metrics_rx(
    species: str,
    risk: str,
    biomarkers: list[str],
    red_flags: list[str],
) -> tuple[dict[str, Any], dict[str, Any], list[str]]:
    g6pd_def = any("g6pd" in rf.lower() for rf in red_flags) or any("g6pd: deficient" in b.lower() for b in biomarkers)
    if risk == "Critical" or species == "Severe Malaria":
        return (
            {
                "risk_level": "Critical",
                "species_status": species,
                "urgency": "Emergency",
                "biomarkers": biomarkers,
                "red_flags": red_flags or ["Severe malaria criteria triggered"],
            },
            {
                "applicable": True,
                "regimen": "Parenteral Artesunate IV/IM (Emergency Referral)",
                "dosage_summary": "Artesunate 2.4 mg/kg IV/IM at 0h, 12h, 24h, then daily until oral therapy is tolerated.",
                "safety_checks": [
                    "Halt oral antimalarials immediately.",
                    "Refer urgently to FRU / District Hospital; monitor Hb, glucose, and renal function.",
                ],
                "next_steps": [
                    "Call 108 ambulance / proceed to nearest FRU or District Hospital immediately.",
                    "Complete full 3-day oral ACT course once able to swallow after parenteral stabilization.",
                ],
            },
            [
                "Emergency referral to FRU / District Hospital immediately.",
                "Start parenteral Artesunate 2.4 mg/kg IV/IM per ICMR severe malaria protocol.",
            ],
        )

    if species == "P. falciparum":
        safety = ["Verify pregnancy trimester (1st trimester requires Oral Quinine instead of ACT)."]
        if g6pd_def:
            safety.append("G6PD deficiency detected: HOLD Day-2 gametocidal Primaquine.")
        else:
            safety.append("Screen for G6PD / pregnancy before Day-2 single-dose Primaquine (0.75 mg/kg).")
        return (
            {
                "risk_level": "High",
                "species_status": "P. falciparum",
                "urgency": "Urgent",
                "biomarkers": biomarkers,
                "red_flags": red_flags,
            },
            {
                "applicable": True,
                "regimen": "ACT (AS-SP: Artesunate + Sulfadoxine-Pyrimethamine; ACT-AL in NE States)"
                + (" (Day-2 PQ Held)" if g6pd_def else " + Day-2 Primaquine"),
                "dosage_summary": (
                    "Artesunate 4 mg/kg daily x 3 days + SP (25/1.25 mg/kg) single dose Day 1"
                    + ("" if g6pd_def else " + Primaquine 0.75 mg/kg single dose on Day 2")
                    + "."
                ),
                "safety_checks": safety,
                "next_steps": [
                    "Complete all 3 days of ACT even if fever resolves early.",
                    "Report immediately if fever persists after 72 hours (treatment failure check).",
                ],
            },
            [
                "Start weight-based ACT (AS-SP or ACT-AL in NE states) today.",
                "Complete 3-day course and return for 72-hour follow-up if fever persists.",
            ],
        )

    if species == "Mixed":
        safety = [
            "G6PD deficiency: HOLD 14-day Primaquine." if g6pd_def else "Confirm G6PD normal & non-pregnant before 14-day Primaquine."
        ]
        return (
            {
                "risk_level": "High",
                "species_status": "Mixed",
                "urgency": "Urgent",
                "biomarkers": biomarkers,
                "red_flags": red_flags,
            },
            {
                "applicable": True,
                "regimen": "ACT (AS-SP / ACT-AL) + Primaquine 14-day Radical Cure" if not g6pd_def else "ACT (AS-SP / ACT-AL) — PQ Held",
                "dosage_summary": (
                    "3-day ACT for P. falciparum"
                    + ("" if g6pd_def else " + Primaquine 0.25 mg/kg/day x 14 days for P. vivax hypnozoites")
                    + "."
                ),
                "safety_checks": safety,
                "next_steps": [
                    "Complete full ACT + 14-day radical cure schedule under ASHA supervision.",
                ],
            },
            [
                "Start weight-based ACT immediately and follow 14-day radical cure if G6PD normal.",
            ],
        )

    # P. vivax
    safety = [
        "G6PD deficiency: HOLD Primaquine; monitor for relapse."
        if g6pd_def
        else "Confirm non-pregnant, age >= 1 year, and G6PD normal before 14-day Primaquine."
    ]
    return (
        {
            "risk_level": risk if risk in {"Moderate", "High", "Critical"} else "Moderate",
            "species_status": "P. vivax",
            "urgency": "Same-Day",
            "biomarkers": biomarkers,
            "red_flags": red_flags,
        },
        {
            "applicable": True,
            "regimen": "Chloroquine (3 days) + Primaquine (14 days Radical Cure)"
            if not g6pd_def
            else "Chloroquine (3 days) — Primaquine Held",
            "dosage_summary": (
                "Chloroquine 10 mg/kg (Day 1), 10 mg/kg (Day 2), 5 mg/kg (Day 3)"
                + ("" if g6pd_def else " + Primaquine 0.25 mg/kg/day for 14 days")
                + "."
            ),
            "safety_checks": safety,
            "next_steps": [
                "Complete all 14 days of Primaquine to prevent P. vivax liver-stage relapse.",
                "Stop Primaquine and contact PHC immediately if dark urine or yellowing of eyes occurs.",
            ],
        },
        [
            "Start 3-day Chloroquine + 14-day Primaquine radical cure (if G6PD normal & non-pregnant).",
            "Follow up with ASHA worker on Day 3, Day 7, and Day 14.",
        ],
    )


# ---------------------------------------------------------------------------
# 6 LangGraph Nodes
# ---------------------------------------------------------------------------

_OFF_TOPIC_KEYWORDS = (
    "cricket", "ipl score", "movie", "bollywood", "tollywood", "capital of", "president of",
    "prime minister", "weather", "recipe", "joke", "poem", "song", "stock price",
    "bitcoin", "crypto", "write python", "java code", "football", "translate ",
)

_HEALTH_DOMAIN_ANCHORS = (
    "malaria", "fever", "chill", "pain", "symptom", "test", "rdt", "smear", "blood", "report",
    "result", "hb", "hemoglobin", "platelet", "g6pd", "medicine", "tablet", "dose", "primaquine",
    "chloroquine", "artesunate", "act", "falciparum", "vivax", "mosquito", "breeding", "stagnant",
    "health", "sick", "unwell", "doctor", "phc", "asha", "hospital", "104", "108", "abdm", "ihip",
    "fhir", "hpr", "case", "patient", "vault", "care", "treatment", "prevent", "llin", "irs",
    "dry day", "friday dry day", "ncvbdc", "nvbdcp", "26 sept", "26 september", "september 26",
    "advisory", "1-3-7", "paderu", "alluri", "chintapalli", "araku", "vector control", "larvicid",
    "temephos", "surveillance", "inspection", "9-point", "9 point", "10-point", "10 point",
    "administrative order", "radical cure", "antimalarial", "quinine", "relapse", "parasit",
    "anopheles", "elimination", "outbreak", "bed net", "sub-center", "subcenter",
    "work calendar", "phc ranking", "dpdp", "icmr", "edct", "abha", "dm&ho",
    # Multi-disease NCVBDC & IDSP anchors
    "dengue", "chikungunya", "yellow fever", "zika", "japanese encephalitis", "encephalitis",
    "filariasis", "elephantiasis", "lymphedema", "hydrocele", "kala-azar", "kala azar",
    "leishmaniasis", "pkdl", "diarrhea", "diarrhoea", "cholera", "dehydration", "dysentery",
    "loose stool", "watery stool", "zinc", "aedes", "culex", "sandfly", "typhoid",
    "scrub typhus", "eschar", "ns1", "microcephaly", "rk39", "amphotericin", "paracetamol",
    "nsaid", "aspirin", "ringer", "polyarthralgia", "jaundice", "seizure", "splenomegaly",
    "chlorination", "vector-borne", "vector borne", "waterborne",
    "vaccine", "rts,s", "r21", "matrix-m", "hbhi", "leptospirosis", "weil", "doxycycline",
    "ceftriaxone", "azithromycin", "haematocrit", "hematocrit", "bioassay", "insecticide resistance",
    "giemsa", "cross-checking", "faine", "per man-hour",
    "pfhrp2", "pfhrp3", "pfkelch13", "k13", "pldh", "therapeutic efficacy",
    "ivermectin", "diethylcarbamazine", "albendazole", "sa 14-14-2", "mannitol",
    "diazepam", "lorazepam", "phenytoin", "stop diarrhoea", "stop diarrhea",
    "halazone", "bleaching powder", "rice-water", "anemia mukt bharat", "anemia", "anaemia",
    "జ్వరం", "మలేరియా", "డెంగ్యూ", "చికున్గున్యా", "విరేచనాలు", "ఒంట్లో", "బాగోలేదు", "నొప్పి", "మందు", "రిపోర్ట్", "దోమ", "ఆరోగ్యం", "రక్తం",
    "చలి", "దోమతెర", "నీళ్ల", "గర్భిణి", "శుక్రవారం", "రక్త", "పరీక్ష", "వాంతులు", "డ్రై డే",
    "बुखार", "मलेरिया", "डेंगू", "चिकनगुनिया", "दस्त", "हैजा", "तबीयत", "दर्द", "दवा", "गोली", "रिपोर्ट", "मच्छर", "स्वास्थ्य", "खून",
    "मच्छरदानी", "शुक्रवार", "गर्भवती", "जांच", "ड्राई डे",
)

_MULTILINGUAL_EXPANSIONS: dict[str, str] = {
    "చలి జ్వరం": "malaria fever chills rdt blood test treatment",
    "జ్వరం": "fever malaria dengue rdt test",
    "దోమతెర": "llin mosquito net bed net prevention",
    "నీళ్ల విరేచనాలు": "diarrhea add cholera ors zinc dehydration",
    "విరేచనాలు": "diarrhea add ors zinc dehydration",
    "డెంగ్యూ": "dengue ns1 paracetamol nsaid platelet",
    "గర్భిణి": "pregnancy pregnant contraindicated primaquine chloroquine",
    "శుక్రవారం": "friday dry day source reduction stagnant water",
    "రక్త పరీక్ష": "rdt microscopy blood test slide",
    "మలేరియా": "malaria vivax falciparum chloroquine primaquine act",
    "మच्छरदानी": "llin mosquito net prevention",
    "मच्छरदानी": "llin mosquito net prevention",
    "शुक्रवार": "friday dry day source reduction stagnant water",
    "बुखार": "malaria dengue fever rdt test",
    "दस्त": "diarrhea add ors zinc dehydration",
    "डेंगू": "dengue ns1 paracetamol platelet",
    "गर्भवती": "pregnancy pregnant contraindicated primaquine chloroquine",
    "मलेरिया": "malaria vivax falciparum chloroquine primaquine act",
    "खून की जांच": "rdt microscopy blood test slide",
}


def expand_multilingual_query(query: str) -> str:
    """Append canonical English clinical terms for Telugu/Hindi phrases to boost hybrid retrieval."""
    if not query:
        return ""
    q_low = query.lower()
    extras: list[str] = []
    for phrase, eng in _MULTILINGUAL_EXPANSIONS.items():
        if phrase in q_low:
            extras.append(eng)
    return f"{query} {' '.join(extras)}".strip() if extras else query

_DOMAIN_ACRONYM_RE = re.compile(
    r"\b(?:1[\s\-–]+3[\s\-–]+7|137|sla|vc[1-6]|vc1[\s\-–]+vc6|m[1-4]|asr|anm|mphw|mts|mpheo|dvbd|dmo|dmho|racd|rrt|gis|iec|bcc|api|aber|spr|sfr|pf|pv|je|aes|add|ors|ns1|lf|mda|mmdp|ida|dec|ihr|icvp|uip|idsp|niced|auf|dss|gbs|rk39|lamb)\b",
    re.IGNORECASE,
)

_PREVENTION_KEYWORDS = (
    "prevent", "prevention", "llin", "mosquito net", "bed net", "irs",
    "dry day", "stagnant water", "breeding", "larvicid", "temephos", "vector control",
)

_TREATMENT_KEYWORDS = ("treat", "regimen", "chloroquine", "primaquine", "artesunate")


def _has_health_or_domain_anchor(q_low: str) -> bool:
    return any(h in q_low for h in _HEALTH_DOMAIN_ANCHORS) or bool(_DOMAIN_ACRONYM_RE.search(q_low))


def _is_question_or_clinical_query(q_low: str) -> bool:
    """Return True when the utterance looks like an informational or clinical question rather than a UI action."""
    if "?" in q_low:
        return True
    if re.search(
        r"\b(how|what|why|when|where|which|who|explain|describe|tell me|can you|should i|is it|are there|does|do i|prevent|prevention|treatment|regimen|dosage|dose|side effect|symptoms? of|summarize|summary|status)\b",
        q_low,
    ):
        return True
    if any(
        k in q_low
        for k in (
            "falciparum", "vivax", "primaquine", "chloroquine", "artesunate",
            "g6pd", "hemoglobin", "platelet", "fhir", "abdm", "ihip", "dpdp", "llin", "irs",
            "dry day", "ncvbdc", "advisory", "paderu", "alluri", "rdt", "asha",
            "dengue", "chikungunya", "yellow fever", "zika", "encephalitis", "filariasis",
            "kala-azar", "kala azar", "leishmaniasis", "diarrhea", "diarrhoea", "cholera",
            "dehydration", "typhoid", "scrub typhus", "aedes", "culex", "sandfly", "ns1",
        )
    ) or bool(_DOMAIN_ACRONYM_RE.search(q_low)):
        return True
    return False


_LANG_ALIAS_MAP: dict[str, str] = {
    "telugu": "te", "తెలుగు": "te", "tenglish": "te", "telglish": "te",
    "hindi": "hi", "हिन्दी": "hi", "हिंदी": "hi", "hinglish": "hi",
    "tamil": "ta", "தமிழ்": "ta", "tanglish": "ta",
    "kannada": "kn", "ಕನ್ನಡ": "kn", "kanglish": "kn",
    "malayalam": "ml", "മലയാളം": "ml", "manglish": "ml",
    "bengali": "bn", "বাংলা": "bn",
    "marathi": "mr", "मराठी": "mr",
    "gujarati": "gu", "ગુજરાતી": "gu",
    "punjabi": "pa", "ਪੰਜਾਬੀ": "pa",
    "odia": "or", "oriya": "or", "ଓଡ଼ିଆ": "or",
    "urdu": "ur", "اردو": "ur",
    "english": "en",
}

_LANG_NAME_PAT = "|".join(sorted((re.escape(k) for k in _LANG_ALIAS_MAP), key=len, reverse=True))
_NEGATED_LANG_RE = re.compile(
    rf"(?:don'?t|do\s+not|not|stop|never|no|avoid)\s+(?:talk|speak|reply|answer|chat|use)?\s*(?:in\s+|to\s+)?(?:{_LANG_NAME_PAT})\b|"
    rf"(?:{_LANG_NAME_PAT})\s+(?:vaddu|oddu|nahi|mat|bandh|venda|beda)\b",
    flags=re.IGNORECASE,
)
_SWITCH_VERB_RE = re.compile(
    r"(?:talk\s+in|speak\s+in|speak|reply\s+in|answer\s+in|chat\s+in|tell\s+me\s+in|"
    r"switch\s+to|switch\s+language|change\s+language|language\s+mode|"
    r"lo\s+matlad|lo\s+chepp|తెలుగులో|mein\s+baat|me\s+baat|mein\s+bolo|me\s+bolo|"
    r"हिंदी\s*में|हिन्दी\s*में|la\s+pesu|la\s+sollunga|தமிழில்|tenglish|telglish|hinglish|tanglish)",
    flags=re.IGNORECASE,
)


def _extract_requested_language(q_low: str) -> str | None:
    """Extract target language from natural or negated switch phrases (e.g. 'don't talk in Telugu, talk in Hindi')."""
    q_clean = re.sub(r"[!.,?।]+$", "", q_low).strip()
    if q_clean in _LANG_ALIAS_MAP:
        return _LANG_ALIAS_MAP[q_clean]
    if not _SWITCH_VERB_RE.search(q_low):
        return None
    positive_text = _NEGATED_LANG_RE.sub(" ", q_low)
    matches = list(re.finditer(rf"(?<!\w)({_LANG_NAME_PAT})(?!\w)", positive_text, flags=re.IGNORECASE))
    if not matches:
        return None
    last_token = matches[-1].group(1).lower()
    return _LANG_ALIAS_MAP.get(last_token)


def _detect_romanized_indian_lang(q_low: str) -> str | None:
    """Detect native script or Romanized Tenglish / Hinglish / Tanglish utterances."""
    if any("\u0c00" <= ch <= "\u0c7f" for ch in q_low):
        return "te"
    if any("\u0900" <= ch <= "\u097f" for ch in q_low):
        return "hi"
    if any("\u0b80" <= ch <= "\u0bff" for ch in q_low):
        return "ta"
    if any("\u0c80" <= ch <= "\u0cff" for ch in q_low):
        return "kn"
    if any("\u0d00" <= ch <= "\u0d7f" for ch in q_low):
        return "ml"
    if any("\u0980" <= ch <= "\u09ff" for ch in q_low):
        return "bn"

    if any(
        w in q_low
        for w in (
            "naaku", "naku", "jwaram", "noppulu", "matladu", "cheppu", "bagunnanu", "bagunnara",
            "ela unnaru", "em tinali", "bhayamga", "mandulu", "tala noppi", "neerasam", "telugu lo", "aapu",
            "dhanyavadalu", "thaggindi",
        )
    ):
        return "te"
    if any(
        w in q_low
        for w in (
            "mujhe", "bukhar", "kaise ho", "kya haal", "kya khau", "kya khana", "baat karo",
            "batao", "dar lag", "theek hoon", "dawai", "badan dard", "sir dard", "kamzori",
            "hindi mein", "hindi me", "ruko", "shukriya", "tabiyat kharab",
        )
    ):
        return "hi"
    if any(
        w in q_low
        for w in (
            "enakku", "kaichal", "eppadi", "pesu", "sollunga", "sapidanum", "marunthu",
            "bayama", "tamil la", "nandri", "nalla irukken",
        )
    ):
        return "ta"
    return None


def node_intent_router(state: AgentState) -> AgentState:
    q = (state.get("query") or "").strip()
    q_low = q.lower()
    q_clean = re.sub(r"[!.,?।]+$", "", q_low).strip()
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("intent_router")

    client_action: dict[str, Any] | None = None
    intent = "clinical_qa"
    effective_lang = (state.get("lang_code") or "en").strip().lower()[:2] or "en"
    has_nav_verb = any(k in q_low for k in ("open ", "go to ", "show ", "navigate to ", "తెరవండి", "खोलो"))
    is_question = _is_question_or_clinical_query(q_low)

    req_lang = _extract_requested_language(q_low)

    # 1a. Language switch (negation-aware: e.g. "don't talk in Telugu, talk in Hindi")
    if req_lang is not None:
        intent = "language_switch"
        effective_lang = req_lang
        client_action = {"type": "SWITCH_LANGUAGE", "lang_code": req_lang, "target": req_lang}
    # 1b. Barge-in / polite pause
    elif re.fullmatch(
        r"(stop|wait|hold on|pause|no no no|no+ please|aapu|ruko|chup|ఆపు|రుకో|रुको)[!.,?\s]*",
        q_low,
    ):
        intent = "barge_in"
    # 1c. Warm Friend Greetings & Casual Check-ins (EN / TE / HI / TA + Romanized)
    elif (
        re.fullmatch(
            r"(hi|hello|hey|namaste|vanakkam|hii+|hey friend|how are you|how r u|"
            r"ela unnaru|bagunnara|kaise ho|kya haal|eppadi irukinga|"
            r"నమస్కారం|హాయ్|ఎలా ఉన్నారు|नमस्ते|कैसे हो|क्या हाल है|வணக்கம்)[!.,?\s]*",
            q_low,
        )
        or any(
            p in q_clean
            for p in ("how are you", "how are you doing", "ela unnaru", "bagunnara", "ఎలా ఉన్నారు", "कैसे हो", "कैसे हैं", "eppadi irukinga")
        )
    ):
        intent = "greeting"
    # 1d. Gratitude / Thanks
    elif any(
        k in q_clean
        for k in (
            "thank you", "thanks", "thankyou", "thx", "dhanyavadalu", "shukriya", "nandri",
            "థాంక్స్", "ధన్యవాదాలు", "धन्यवाद", "शुक्रिया", "நன்றி",
        )
    ) and len(q_clean.split()) <= 8:
        intent = "friend_thanks"
    # 1e. Feeling better / okay
    elif any(
        k in q_clean
        for k in (
            "feeling better", "i am fine", "i'm fine", "im fine", "i am okay", "i'm okay", "much better",
            "bagunnanu", "thaggindi", "theek hoon", "behtar hai", "nalla irukken",
            "బాగున్నాను", "తగ్గింది", "ఇప్పుడు పర్వాలేదు", "ठीक हूँ", "बेहतर महसूस", "अब ठीक",
        )
    ):
        intent = "friend_better"
    # 1f. Worried / scared / stressed
    elif any(
        k in q_low
        for k in (
            "scared", "worried", "anxious", "nervous", "afraid", "panic", "stressed",
            "bhayamga", "bhayam", "tension ga", "dar lag", "bayama",
            "భయంగా", "టెన్షన్", "ఆందోళన", "डर", "चिंता", "घबराहट",
        )
    ):
        intent = "friend_worried"
    # 1g. Food / diet / water advice
    elif any(
        k in q_low
        for k in (
            "what to eat", "what should i eat", "diet", "food", "drink", "eat during",
            "em tinali", "kya khau", "kya khana", "enna sapidanum",
            "ఏం తినాలి", "ఆహారం", "నీళ్ళు", "क्या खाऊं", "क्या खाना", "खाना पीना",
        )
    ) and not any(t in q_low for t in ("tablet", "dose", "medicine", "primaquine", "chloroquine")):
        intent = "friend_diet"
    # 2. Go back / close
    elif q_clean in {"back", "close", "go back", "వెనక్కి", "वापस"} or any(
        k in q_low for k in ("go back", "previous screen", "navigate back", "వెనక్కి", "वापस", "पीछे जाओ")
    ):
        intent = "navigation"
        client_action = {"type": "GO_BACK"}
    # 3. Helpline 104
    elif any(k in q_low for k in ("call 104", "helpline", "call doctor", "104", "హెల్ప్‌లైన్", "हेल्पलाइन")) and not is_question:
        intent = "helpline"
        client_action = {"type": "CALL_HELPLINE", "number": "104"}
    # 4. Theme toggle
    elif any(k in q_low for k in ("toggle theme", "dark mode", "light mode", "switch theme")):
        intent = "theme_toggle"
        client_action = {"type": "TOGGLE_THEME"}
    # 5. Language switch (explicit command or standalone language name across Indian languages)
    elif (
        any(
            k in q_low
            for k in (
                "switch language", "change language", "switch to ", "language mode", "తెలుగులో", "हिंदी में",
            )
        )
        or q_clean in {
            "తెలుగు", "हिन्दी", "हिंदी", "தமிழ்", "ಕನ್ನಡ", "മലയാളം", "বাংলা", "मराठी", "ગુજરાતી",
            "telugu", "hindi", "english", "tamil", "kannada", "malayalam", "bengali", "marathi", "gujarati", "punjabi", "odia", "urdu",
        }
    ):
        intent = "language_switch"
        lang_map = {
            "telugu": "te", "తెలుగు": "te",
            "hindi": "hi", "हिन्दी": "hi", "हिंदी": "hi",
            "tamil": "ta", "தமிழ்": "ta",
            "kannada": "kn", "ಕನ್ನಡ": "kn",
            "malayalam": "ml", "മലയാളം": "ml",
            "bengali": "bn", "বাংলা": "bn",
            "marathi": "mr", "मराठी": "mr",
            "gujarati": "gu", "ગુજરાતી": "gu",
            "punjabi": "pa", "odia": "or", "urdu": "ur", "english": "en",
        }
        target_lang = "en"
        for k_l, code_l in lang_map.items():
            if k_l in q_low:
                target_lang = code_l
                break
        client_action = {"type": "SWITCH_LANGUAGE", "lang_code": target_lang, "target": target_lang}
    # 6. Hands-free Upload Report / Scan Report into Health Vault
    elif any(
        k in q_low
        for k in (
            "upload report", "upload my report", "scan report", "add report", "upload document",
            "రిపోర్ట్ అప్లోడ్", "రిపోర్ట్ స్కాన్", "रिपोर्ट अपलोड",
        )
    ):
        intent = "navigation"
        client_action = {"type": "TRIGGER_VAULT_UPLOAD", "target": "vault"}
    # 7. Hands-free Start Danger Camera (Stagnant Water / Mosquitoes)
    elif any(
        k in q_low
        for k in (
            "danger camera", "open camera", "take photo", "capture hazard", "photo of stagnant",
            "ఫోటో తీయండి", "కెమెరా", "फोटो लो", "कैमरा",
        )
    ):
        intent = "navigation"
        client_action = {"type": "START_DANGER_CAMERA", "target": "hazards"}
    # 8. Explain My Result / Vault Analysis (returns clinical dossier + opens Vault analysis)
    elif any(
        k in q_low
        for k in (
            "explain my result", "explain my report", "what does my result", "my test result",
            "analyze my report", "నా రిజల్ట్", "నా రిపోర్ట్ వివరించు", "मेरी रिपोर्ट बताओ", "मेरा रिजल्ट",
        )
    ):
        intent = "patient_summary"
        client_action = {"type": "EXPLAIN_MY_RESULT", "target": "vault", "doc_id": state.get("doc_id")}
    # 9. Open vault analysis for a specific doc_id
    elif state.get("doc_id") is not None and any(k in q_low for k in ("analyze", "analysis", "explain report", "vault analysis")):
        intent = "vault_analysis"
        client_action = {"type": "OPEN_VAULT_ANALYSIS", "doc_id": state.get("doc_id")}
    # 7. Log dose taken (EN + TE + HI)
    elif any(
        k in q_low
        for k in (
            "took dose", "took my dose", "took medicine", "took tablet", "log dose", "completed dose",
            "మందు వేసుకున్నాను", "గోలీ వేసుకున్నాను", "మాత్ర వేసుకున్నాను", "गोली खा ली", "दवा ले ली", "दवा ली",
        )
    ):
        intent = "log_dose"
        client_action = {"type": "LOG_DOSE"}
    # 8. Report fever / chills / body pain / feeling unwell (EN + TE + HI) — distinguish from pure educational questions
    elif any(
        k in q_low
        for k in (
            "i have fever", "report fever", "got fever", "high fever", "chills", "body pain",
            "not feeling well", "feeling unwell", "feeling sick", "unwell", "headache", "weakness", "vomiting",
            "naaku jwaram", "naku jwaram", "jwaram undi", "ollu noppulu", "tala noppi",
            "mujhe bukhar", "bukhar hai", "badan dard", "sir dard", "tabiyat kharab",
            "enakku kaichal", "kaichal irukku",
            "నాకు జ్వరం", "జ్వరం ఉంది", "చలి జ్వరం", "ఒళ్ళు నొప్పులు",
            "ఒంట్లో బాలేదు", "బాగోలేదు", "అనారోగ్యంగా", "నీరసం", "తలనొప్పి", "వాంతులు",
            "मुझे बुखार", "बुखार है", "ठंड लग रही है", "बदन दर्द",
            "तबीयत खराब", "अच्छा नहीं लग रहा", "कमजोरी", "सिरदर्द", "उल्टी",
        )
    ) and not (is_question and not any(p in q_low for p in ("i have", "got fever", "not feeling", "naaku", "naku", "mujhe", "enakku", "నాకు", "मुझे"))):
        intent = "report_fever"
        client_action = {"type": "REPORT_FEVER"}
    # 9. Flexible natural voice navigation (with or without "open " prefix)
    elif has_nav_verb or (not is_question and len(q_clean.split()) <= 6):
        if any(
            t in q_low
            for t in (
                "health vault", "vault", "my reports", "scan reports", "reports folder", "folder", "document",
                "హెల్త్ వాల్ట్", "వాల్ట్", "రిపోర్ట్స్", "हेल्थ वॉल्ट", "रिपोर्ट्स", "वॉल्ट",
            )
        ):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "vault"}
        elif any(
            t in q_low
            for t in (
                "report danger", "stagnant water", "mosquitoes", "mosquito", "garbage", "breeding", "cleanup",
                "hazard", "danger", "దోమలు", "మురుగు నీరు", "डेंजर", "मच्छर", "गंदगी",
            )
        ):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "hazards"}
        elif any(
            t in q_low
            for t in ("records", "my records", "case history", "cases", "case", "patient", "రికార్డులు", "కేసులు", "रिकॉर्ड")
        ):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "cases"}
        elif any(t in q_low for t in ("go home", "dashboard", "home", "హోమ్", "होम")):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "home"}
        elif any(t in q_low for t in ("ai chat", "talk to ai", "assistant", "chat", "ఏఐ చాట్")):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "chat"}
        elif any(t in q_low for t in ("profile", "my profile", "account", "ప్రొఫైల్", "प्रोफाइल")):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "profile"}
        elif any(t in q_low for t in ("more", "settings", "menu")):
            intent = "navigation"
            client_action = {"type": "NAVIGATE", "target": "more"}

    # 10. Health-only guardrail & prevention/summary classification
    if intent == "clinical_qa":
        has_health_anchor = _has_health_or_domain_anchor(q_low)
        if any(k in q_low for k in _OFF_TOPIC_KEYWORDS) and not has_health_anchor:
            intent = "off_topic_redirect"
        elif state.get("doc_id") is None and not has_health_anchor and len(q_clean.split()) >= 3 and is_question:
            intent = "off_topic_redirect"
        elif any(k in q_low for k in _PREVENTION_KEYWORDS) and not any(
            k in q_low for k in _TREATMENT_KEYWORDS
        ):
            intent = "prevention"
        elif any(k in q_low for k in ("my status", "my case", "my report", "my summary", "summarize my")):
            intent = "patient_summary"

    if intent != "language_switch":
        detected_lang = _detect_romanized_indian_lang(q_low)
        if detected_lang:
            effective_lang = detected_lang

    return {
        "intent": intent,
        "client_action": client_action,
        "lang_code": effective_lang,
        "nodes_executed": nodes,
    }


def node_patient_context(state: AgentState) -> AgentState:
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("patient_context")

    db: Session | None = state.get("db")
    abha_id = state.get("abha_id")
    doc_id = state.get("doc_id")
    intent = state.get("intent", "clinical_qa")

    active_case_info: dict[str, Any] | None = None
    doc_analysis: dict[str, Any] | None = None
    db_action_result = ""

    if db is not None and abha_id:
        active_case = (
            db.query(MalariaCase)
            .filter(MalariaCase.abha_id == abha_id)
            .order_by(MalariaCase.created_at.desc())
            .first()
        )
        if active_case:
            active_case_info = {
                "id": active_case.id,
                "case_uid": active_case.case_uid,
                "patient_name": active_case.patient_name,
                "species": active_case.species,
                "clinical_state": active_case.clinical_state,
                "regimen_name": active_case.regimen_name,
                "pq_days_completed": active_case.pq_days_completed,
                "pq_total_days": active_case.pq_total_days,
            }

            if intent in {"log_dose", "report_fever"}:
                existing_count = (
                    db.query(FollowUpLog)
                    .filter(FollowUpLog.case_id == active_case.id)
                    .count()
                )
                day_num = existing_count + 1
                is_dose = intent == "log_dose"
                log = FollowUpLog(
                    case_id=active_case.id,
                    day_number=day_num,
                    dose_taken=is_dose,
                    fever_present=not is_dose,
                    notes=f"Voice/Chat command ({state.get('lang_code', 'en')}): {state.get('query', '')[:140]}",
                )
                db.add(log)
                if is_dose and active_case.pq_total_days > 0 and active_case.pq_days_completed < active_case.pq_total_days:
                    active_case.pq_days_completed += 1
                db.commit()
                active_case_info["pq_days_completed"] = active_case.pq_days_completed
                db_action_result = (
                    f"Logged Day {day_num} dose for {active_case.patient_name} ({active_case.case_uid})."
                    if is_dose
                    else f"Logged fever alert on Day {day_num} for {active_case.patient_name} ({active_case.case_uid})."
                )

    if db is not None and doc_id is not None:
        doc = db.query(CitizenDocument).filter(CitizenDocument.id == doc_id).first()
        if doc is not None:
            from pathlib import Path

            p = Path(doc.stored_path)
            raw_bytes = p.read_bytes() if p.exists() else (doc.extracted_text or "").encode("utf-8")
            case_obj = db.query(MalariaCase).filter(MalariaCase.id == doc.case_id).first() if doc.case_id else None
            doc_analysis = analyze_medical_document(
                file_name=doc.file_name,
                content_type=doc.content_type or "",
                raw_bytes=raw_bytes,
                notes=doc.notes or "",
                report_type=doc.folder or "",
                case=case_obj,
            )

    return {
        "active_case_info": active_case_info,
        "doc_analysis": doc_analysis,
        "db_action_result": db_action_result,
        "nodes_executed": nodes,
    }


def node_hybrid_embeddings(state: AgentState) -> AgentState:
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("hybrid_embeddings")

    index: SovereignEmbeddingIndex = state["index"]
    query = state.get("query", "")
    top_k = state.get("top_k", 4)
    patient_chunks = state.get("patient_chunks") or []
    intent = state.get("intent", "clinical_qa")

    # For doc_analysis, enrich query with extracted species/biomarkers
    doc_analysis = state.get("doc_analysis")
    disease = (state.get("disease") or "").strip()
    role = (state.get("role") or "").strip().lower()
    search_query = expand_multilingual_query(query)
    if role and role not in {"citizen", "public"}:
        search_query = f"{search_query} {role.replace('_', ' ')}".strip()
    if disease and disease.lower() not in {"all", "all diseases"}:
        if disease.lower() not in search_query.lower():
            search_query = f"{disease} {search_query}".strip()
        if intent == "off_topic_redirect" and not any(k in query.lower() for k in _OFF_TOPIC_KEYWORDS):
            intent = "clinical_qa"
    if doc_analysis:
        sp = doc_analysis.get("extracted_species", "")
        bios = " ".join(doc_analysis.get("biomarkers") or [])
        rfs = " ".join(doc_analysis.get("red_flags") or [])
        search_query = f"{query} {sp} {bios} {rfs}".strip()

    boost_patient = bool(state.get("patient_snapshot")) and (
        intent in {"patient_summary", "log_dose", "report_fever"}
        or any(w in query.lower() for w in ("my", "me", "vault", "report", "case", "abha"))
    )

    res = index.hybrid_search(
        search_query,
        top_k=top_k,
        extra_chunks=patient_chunks,
        boost_patient=boost_patient,
        hops=2,
    )
    hits = res["hits"]
    # Rescue domain queries tentatively marked off_topic_redirect when RAG retrieves a high-scoring chunk
    # (unless the query explicitly matched an off-topic keyword).
    q_low = query.lower()
    if (
        intent == "off_topic_redirect"
        and hits
        and hits[0][1] >= 0.045
        and not any(k in q_low for k in _OFF_TOPIC_KEYWORDS)
    ):
        intent = (
            "prevention"
            if any(k in q_low for k in _PREVENTION_KEYWORDS)
            and not any(k in q_low for k in _TREATMENT_KEYWORDS)
            else "clinical_qa"
        )
    return {
        "intent": intent,
        "hybrid_hits": hits,
        "hop_trace": res["hop_trace"],
        "graph_edges": res["graph_edges"],
        "nodes_executed": nodes,
    }


def node_wired_graph_transfer(state: AgentState) -> AgentState:
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("wired_graph_transfer")

    hits = state.get("hybrid_hits") or []
    hop_trace = state.get("hop_trace") or []
    index: SovereignEmbeddingIndex = state["index"]

    linked_topics: list[str] = []
    seen: set[str] = set()
    for ch, _sc in hits:
        topic = f"{ch.section}"
        if topic not in seen:
            seen.add(topic)
            linked_topics.append(topic)
        for edge in index.graph.neighbors(ch.chunk_id)[:3]:
            target = index.graph.chunks_by_id.get(edge.target_id)
            if target and target.section not in seen:
                seen.add(target.section)
                linked_topics.append(target.section)

    return {
        "linked_topics": linked_topics[:6],
        "hop_trace": hop_trace,
        "nodes_executed": nodes,
    }


def node_clinical_metrics_rx(state: AgentState) -> AgentState:
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("clinical_metrics_rx")

    risk_metrics, prescription, what_to_do = compute_clinical_metrics_and_rx(
        query=state.get("query", ""),
        intent=state.get("intent", "clinical_qa"),
        doc_analysis=state.get("doc_analysis"),
        active_case=state.get("active_case_info"),
    )
    return {
        "risk_metrics": risk_metrics,
        "prescription": prescription,
        "what_should_be_done": what_to_do,
        "nodes_executed": nodes,
    }


def _is_garbled_llm_text(text: str) -> bool:
    """Return True if LLM output contains garbled '????' loops (>3 consecutive '?' or >30% '?' chars)."""
    if not text or not text.strip():
        return True
    if re.search(r"\?{4,}", text):
        return True
    q_count = text.count("?")
    return (q_count / len(text)) > 0.30


def _try_neural_llm_reply(
    *,
    query: str,
    lang: str,
    hits: list[tuple[SemanticChunk, float]],
    risk_metrics: dict[str, Any],
    history: list[dict[str, Any]],
    intent: str,
) -> dict[str, Any] | None:
    """Try Qwen SLM via neural_llm.generate_empathetic_reply when explicitly enabled; return None otherwise."""
    if os.getenv("ENABLE_LOCAL_QWEN_CHAT", "false").strip().lower() != "true":
        return None
    try:
        from app import neural_llm  # type: ignore[attr-defined]
    except Exception:
        return None
    fn = getattr(neural_llm, "generate_empathetic_reply", None)
    if not callable(fn):
        return None
    try:
        res = fn(
            user_query=query,
            lang=lang,
            retrieved_chunks=[
                {"text": ch.text, "snippet": ch.text[:260], "file": ch.file, "section": ch.section}
                for ch, _ in hits
            ],
            clinical_metrics=risk_metrics,
            history=history,
            intent=intent,
        )
        if not isinstance(res, dict):
            return None
        candidate = str(res.get("answer") or res.get("reply") or res.get("text") or "")
        if _is_garbled_llm_text(candidate):
            return None
        spoken = res.get("spoken_text")
        if isinstance(spoken, str) and spoken.strip() and _is_garbled_llm_text(spoken):
            res = {**res, "spoken_text": ""}
        return res
    except Exception:
        return None


def _empathy_ack_prefix(lang: str, query_low: str, intent: str) -> str:
    """Return a warm Indian PHC bedside acknowledgement when the patient mentions fever, pain, chills, or stress."""
    has_distress = intent == "report_fever" or any(
        k in query_low
        for k in (
            "fever", "chills", "pain", "ache", "weak", "vomit", "headache", "worried", "scared", "sick",
            "జ్వరం", "నొప్పి", "చలి", "బాధ", "नीరసం",
            "बुखार", "दर्द", "ठंड", "कमजोरी", "परेशान", "तकलीफ",
        )
    )
    if not has_distress:
        return ""
    if lang == "te":
        return "నేను మీ బాధను అర్థం చేసుకోగలను. జ్వరం లేదా ఒళ్ళు నొప్పులతో మీరు ఇబ్బంది పడుతున్నారని నాకు తెలుసు, దయచేసి కంగారుపడకండి."
    if lang == "hi":
        return "मैं आपकी तकलीफ समझ सकता हूँ। बुखार, ठंड या शरीर में दर्द बहुत परेशान कर सकता है, लेकिन घबराएं नहीं, हम साथ मिलकर सही कदम उठाएंगे।"
    return "I understand how uncomfortable fever, chills, or body pain can feel, and I am here to help you through this safely."


def _polite_action_confirmation(lang: str, client_action: dict[str, Any]) -> str:
    """Return a polite, warm spoken confirmation for navigation and UI client actions."""
    atype = client_action.get("type", "")
    target = client_action.get("target", "screen")
    if atype == "SWITCH_LANGUAGE":
        target_lang = (client_action.get("lang_code") or client_action.get("target") or lang).lower()
        if target_lang == "te":
            return "సరే మిత్రమా! ఇకనుండి నేను మీతో తెలుగులోనే ఫ్రెండ్లీగా మాట్లాడతాను. చెప్పండి, ఇప్పుడు మీకు ఎలా ఉంది?"
        if target_lang == "hi":
            return "बिल्कुल दोस्त! अब से मैं आपसे हिंदी में ही बात करूँगा। बताइए, अभी आप कैसा महसूस कर रहे हैं?"
        if target_lang == "ta":
            return "சரி நண்பா! இனி நான் உங்களுடன் தமிழிலேயே பேசுகிறேன். சொல்லுங்கள், இப்போது எப்படி இருக்கிறீர்கள்?"
        if target_lang == "kn":
            return "ಸರಿ ಸ್ನೇಹಿತ! ಇನ್ನು ಮುಂದೆ ನಾನು ನಿಮ್ಮೊಂದಿಗೆ ಕನ್ನಡದಲ್ಲೇ ಮಾತನಾಡುತ್ತೇನೆ. ಹೇಳಿ, ಈಗ ನಿಮಗೆ ಹೇಗಿದೆ?"
        return "Sure friend! I'll talk with you in English from now on. Tell me, how are you feeling right now?"
    if lang == "te":
        if atype == "NAVIGATE":
            target_te = {
                "vault": "మీ హెల్త్ వాల్ట్",
                "hazards": "దోమలు మరియు మురుగు నీటి ఫిర్యాదు స్క్రీన్",
                "cases": "మీ రికార్డులు మరియు కేసుల వివరాలు",
                "home": "హోమ్ స్క్రీన్",
                "chat": "ఏఐ ఆరోగ్య సహాయకుడు",
                "profile": "మీ ప్రొఫైల్",
                "more": "సెట్టింగ్స్",
            }.get(target, target)
            return f"తప్పకుండా, {target_te} ఇప్పుడే తెరుస్తున్నాను."
        if atype == "TRIGGER_VAULT_UPLOAD":
            return "తప్పకుండా, మీ హెల్త్ వాల్ట్ తెరిచి రిపోర్ట్ అప్‌లోడ్ ఆప్షన్ చూపిస్తున్నాను."
        if atype == "START_DANGER_CAMERA":
            return "తప్పకుండా, దోమలు లేదా మురుగు నీటి ఫోటో తీయడానికి కెమెరా తెరుస్తున్నాను."
        if atype == "GO_BACK":
            return "తప్పకుండా, వెనక స్క్రీన్‌కు వెళ్తున్నాను."
        if atype == "CALL_HELPLINE":
            return "మీ కోసం ఇప్పుడే 104 ఆరోగ్య హెల్ప్‌లైన్‌కు కనెక్ట్ చేస్తున్నాను."
        if atype == "TOGGLE_THEME":
            return "డిస్‌ప్లే థీమ్‌ను మారుస్తున్నాను."
        if atype == "SWITCH_LANGUAGE":
            return "భాషను మారుస్తున్నాను. ఇకపై మీకు ఈ భాషలో సహాయం చేస్తాను."
    if lang == "hi":
        if atype == "NAVIGATE":
            target_hi = {
                "vault": "आपका हेल्थ वॉल्ट",
                "hazards": "मच्छर और गंदगी शिकायत स्क्रीन",
                "cases": "आपके रिकॉर्ड और केस हिस्ट्री",
                "home": "होम स्क्रीन",
                "chat": "एआई स्वास्थ्य सहायक",
                "profile": "आपकी प्रोफ़ाइल",
                "more": "सेटिंग्स",
            }.get(target, target)
            return f"जी बिल्कुल, {target_hi} अभी खोल रहा हूँ।"
        if atype == "TRIGGER_VAULT_UPLOAD":
            return "जी बिल्कुल, हेल्थ वॉल्ट खोलकर रिपोर्ट अपलोड करने का विकल्प दिखा रहा हूँ।"
        if atype == "START_DANGER_CAMERA":
            return "जी बिल्कुल, मच्छर या गंदे पानी की फोटो लेने के लिए कैमरा खोल रहा हूँ।"
        if atype == "GO_BACK":
            return "जी बिल्कुल, पिछली स्क्रीन पर वापस जा रहे हैं।"
        if atype == "CALL_HELPLINE":
            return "आपको अभी 104 स्वास्थ्य हेल्पलाइन से जोड़ रहा हूँ।"
        if atype == "TOGGLE_THEME":
            return "डिस्प्ले थीम बदल रहा हूँ।"
        if atype == "SWITCH_LANGUAGE":
            return "भाषा बदल रहा हूँ। अब मैं आपसे इसी भाषा में बात करूँगा।"

    if atype == "NAVIGATE":
        target_en = {
            "vault": "your Health Vault",
            "hazards": "the Danger and Mosquito Cleanup reporting screen",
            "cases": "your Records and Case History",
            "home": "the Home dashboard",
            "chat": "the AI Health Assistant",
            "profile": "your Profile",
            "more": "Settings and More",
        }.get(target, target)
        return f"Sure, opening {target_en} for you now."
    if atype == "TRIGGER_VAULT_UPLOAD":
        return "Sure, opening your Health Vault so you can upload your medical report right away."
    if atype == "START_DANGER_CAMERA":
        return "Sure, opening Report Danger so you can capture a photo of stagnant water or mosquito breeding."
    if atype == "GO_BACK":
        return "Sure, going back to the previous screen now."
    if atype == "CALL_HELPLINE":
        return "Connecting you to the 104 Health Helpline right away."
    if atype == "TOGGLE_THEME":
        return "Switching the display theme for you now."
    if atype == "SWITCH_LANGUAGE":
        lc = client_action.get("lang_code", "en").upper()
        return f"Switching assistant language to {lc} for you now."
    return "Done, updating your screen now."


def node_sovereign_voice_synth(state: AgentState) -> AgentState:
    nodes = list(state.get("nodes_executed") or [])
    nodes.append("sovereign_voice_synth")

    query = state.get("query") or ""
    query_low = query.lower()
    intent = state.get("intent", "clinical_qa")
    lang = (state.get("lang_code") or "en").lower()[:2]
    hits = state.get("hybrid_hits") or []
    prescription = state.get("prescription") or {}
    risk_metrics = state.get("risk_metrics") or {}
    client_action = state.get("client_action")
    db_action_result = state.get("db_action_result") or ""
    patient_snapshot = state.get("patient_snapshot")
    live_stats = state.get("live_stats") or {}
    history = state.get("history") or []

    answer_parts: list[str] = []
    llm_spoken_override: str | None = None

    if intent == "off_topic_redirect":
        if lang == "te":
            answer_parts.append(
                "నేను మీ మలేరియా ఆరోగ్యం, రిపోర్టులు మరియు చికిత్సలో సహాయం చేయడానికి మాత్రమే ఇక్కడ ఉన్నాను. మీ ఆరోగ్యం లేదా జ్వరం గురించి ఏదైనా అడగండి, లేదా ఏదైనా స్క్రీన్ తెరవమని చెప్పండి."
            )
        elif lang == "hi":
            answer_parts.append(
                "मैं केवल आपके मलेरिया स्वास्थ्य, जांच रिपोर्ट और उपचार में मदद करने के लिए यहाँ हूँ। कृपया अपनी सेहत, बुखार या रिपोर्ट के बारे में पूछें।"
            )
        else:
            answer_parts.append(
                "I am dedicated strictly to your malaria care, test results, and health navigation. Please ask me about your symptoms, Health Vault reports, or tell me which screen to open."
            )
    elif intent == "barge_in":
        if lang == "te":
            answer_parts.append("సరే మిత్రమా, నేను ఆపాను — చెప్పండి, నేను వింటున్నాను.")
        elif lang == "hi":
            answer_parts.append("जी दोस्त, मैं रुक गया हूँ — बताइए, मैं सुन रहा हूँ।")
        elif lang == "ta":
            answer_parts.append("சரி நண்பா, நான் நிறுத்திவிட்டேன் — சொல்லுங்கள், கேட்கிறேன்.")
        else:
            answer_parts.append("Okay friend, I'm listening — go ahead!")
    elif intent == "greeting":
        if lang == "te":
            answer_parts.append(
                "హాయ్ మిత్రమా! నేను బాగున్నాను, మీరు ఇప్పుడు ఎలా ఉన్నారు? జ్వరం ఉన్నా, మీ రిపోర్ట్ గురించి అడగాలన్నా, నేను మీతోనే ఉన్నాను."
            )
        elif lang == "hi":
            answer_parts.append(
                "नमस्ते दोस्त! मैं ठीक हूँ, आप अभी कैसा महसूस कर रहे हैं? बुखार हो या रिपोर्ट समझनी हो, बेझिझक पूछिए।"
            )
        elif lang == "ta":
            answer_parts.append(
                "வணக்கம் நண்பா! நான் நலமாக இருக்கிறேன், நீங்கள் இப்போது எப்படி இருக்கிறீர்கள்? காய்ச்சல் அல்லது உங்கள் ரிப்போர்ட் பற்றி தயங்காமல் கேளுங்கள்."
            )
        else:
            answer_parts.append(
                "Hey friend! I'm doing great, thanks for asking. How are you feeling today? Tell me if you have fever, want to check your report, or need help with anything."
            )
    elif intent == "friend_thanks":
        if lang == "te":
            answer_parts.append(
                "పర్వాలేదు మిత్రమా, ఎప్పుడైనా అడగండి! చక్కగా విశ్రాంతి తీసుకోండి, గోరువెచ్చని నీరు తాగండి. అవసరమైతే నేను ఇక్కడే ఉన్నాను."
            )
        elif lang == "hi":
            answer_parts.append(
                "अरे बिल्कुल दोस्त, कभी भी पूछिए! अच्छे से आराम कीजिए, गुनगुना पानी पीजिए, और जब भी जरूरत हो मुझे आवाज़ दीजिए।"
            )
        elif lang == "ta":
            answer_parts.append(
                "பரவாயில்லை நண்பா, எப்போது வேண்டுமானாலும் கேளுங்கள்! நன்றாக ஓய்வு எடுங்கள், தண்ணீர் அதிகம் குடியுங்கள்."
            )
        else:
            answer_parts.append(
                "Anytime, friend! Get plenty of rest, keep sipping water, and just tap the mic whenever you want to chat."
            )
    elif intent == "friend_better":
        if lang == "te":
            answer_parts.append(
                "మీరు బాగున్నారని విని చాలా సంతోషంగా ఉంది! అయినా డాక్టర్ చెప్పిన మందుల కోర్సు పూర్తిగా వేసుకోండి, అప్పుడే జ్వరం మళ్లీ రాకుండా ఉంటుంది."
            )
        elif lang == "hi":
            answer_parts.append(
                "यह सुनकर बहुत अच्छा लगा दोस्त! बस अपनी दवाइयों का पूरा कोर्स समय पर पूरा कर लीजिएगा, ताकि बुखार दोबारा न आए।"
            )
        elif lang == "ta":
            answer_parts.append(
                "நீங்கள் நலமாக இருக்கிறீர்கள் என்று கேட்க மிகவும் மகிழ்ச்சி! காய்ச்சல் மீண்டும் வராமல் இருக்க மருந்துகளை முழுமையாக எடுத்துக்கொள்ளுங்கள்."
            )
        else:
            answer_parts.append(
                "I'm so glad to hear you're feeling better! Just remember to finish all your prescribed tablets so the fever stays away for good."
            )
    elif intent == "friend_worried":
        if lang == "te":
            answer_parts.append(
                "మిత్రమా, దయచేసి భయపడకండి — మీరు త్వరలోనే పూర్తిగా కోలుకుంటారు. సరైన సమయానికి పరీక్ష మరియు పూర్తి మందులతో మలేరియా పూర్తిగా నయమవుతుంది. మీ రిపోర్ట్ చూద్దామా, లేక మీ లక్షణాలు చెబుతారా?"
            )
        elif lang == "hi":
            answer_parts.append(
                "दोस्त, बिल्कुल घबराइए मत — आप जल्दी ठीक हो जाएंगे। समय पर जांच और पूरी दवाई लेने से मलेरिया पूरी तरह ठीक हो जाता है। क्या मैं आपकी रिपोर्ट समझाऊँ या आप अपने लक्षण बताना चाहेंगे?"
            )
        elif lang == "ta":
            answer_parts.append(
                "நண்பா, பயப்படாதீர்கள் — நீங்கள் விரைவில் குணமடைவீர்கள். சரியான நேரத்தில் பரிசோதனையும் முழு மருந்தும் எடுத்தால் மலேரியா முற்றிலும் குணமாகும்."
            )
        else:
            answer_parts.append(
                "Hey, take a deep breath — you're going to be okay, and I'm right here with you. Malaria is completely curable when we check it early and finish the tablets. Want me to walk through your latest report together?"
            )
    elif intent == "friend_diet":
        if lang == "te":
            answer_parts.append(
                "జ్వరంలో తేలికపాటి వేడి ఆహారం అంటే పెసరపప్పు అన్నం, గంజి, ఇడ్లీ లేదా సూప్ తీసుకోండి. ఓఆర్ఎస్, కొబ్బరినీరు, గోరువెచ్చని నీరు ఎక్కువగా తాగండి మరియు దోమతెర కింద విశ్రాంతి తీసుకోండి. నూనె, కారం ఎక్కువగా ఉండే ఆహారం తగ్గించండి."
            )
        elif lang == "hi":
            answer_parts.append(
                "बुखार में हल्का और ताज़ा गरम खाना जैसे खिचड़ी, दलिया, दाल-चावल या सूप लें। ओआरएस, नारियल पानी और गुनगुना पानी खूब पिएं और मच्छरदानी में आराम करें। तला-भुना और ज़्यादा मसालेदार खाना अभी न खाएं।"
            )
        elif lang == "ta":
            answer_parts.append(
                "காய்ச்சலின் போது கஞ்சி, இட்லி, பருப்பு சாதம் போன்ற எளிய உணவும் ஓஆர்எஸ், இளநீர், வெதுவெதுப்பான நீரும் அதிகம் எடுத்துக்கொள்ளுங்கள். கொசுவலைக்குள் நன்றாக ஓய்வு எடுங்கள்."
            )
        else:
            answer_parts.append(
                "While recovering, stick to light, warm meals like khichdi, dal-rice, or soup, and drink plenty of water, ORS, or coconut water. Avoid oily or spicy food for a couple of days, and rest well under a mosquito net."
            )
    elif intent in {"navigation", "theme_toggle", "language_switch", "helpline"} and client_action:
        answer_parts.append(_polite_action_confirmation(lang, client_action))
    elif intent in {"log_dose", "report_fever"}:
        ack = _empathy_ack_prefix(lang, query_low, intent)
        if ack:
            answer_parts.append(ack)
        if db_action_result:
            answer_parts.append(db_action_result)
        elif intent == "log_dose":
            if lang == "te":
                answer_parts.append(
                    "మీరు సమయానికి మందు వేసుకోవడం చాలా మంచిది. పూర్తి కోర్సును క్రమం తప్పకుండా పూర్తి చేస్తే మలేరియా మళ్లీ రాకుండా ఉంటుంది."
                )
            elif lang == "hi":
                answer_parts.append(
                    "समय पर दवा लेना बहुत अच्छा कदम है। पूरा कोर्स समय पर पूरा करने से मलेरिया दोबारा होने का खतरा खत्म हो जाता है।"
                )
            else:
                answer_parts.append(
                    "Well done on taking your medicine on time. Completing the full course protects you from relapse."
                )
        else:
            if lang == "te":
                answer_parts.append(
                    "మిత్రమా, జ్వరం లేదా నొప్పితో ఉంటే ఆందోళన పడకండి. నుదుటిపై చల్లని తడి గుడ్డ వేసి, నీరు లేదా ఓఆర్ఎస్ తాగండి, మరియు 24 గంటల్లో సమీప ఆశా లేదా పిహెచ్‌సిలో ఉచిత మలేరియా పరీక్ష చేయించుకోండి. మీకు ఈ జ్వరం ఎప్పటి నుండి ఉంది?"
                )
            elif lang == "hi":
                answer_parts.append(
                    "दोस्त, बुखार या बदन दर्द हो तो घबराएं नहीं। माथे पर ठंडे पानी की पट्टी रखें, खूब पानी या ओआरएस पिएं, और 24 घंटे के अंदर नजदीकी आशा दीदी या पीएचसी में मुफ्त मलेरिया जांच कराएं। यह बुखार कब से है?"
                )
            elif lang == "ta":
                answer_parts.append(
                    "நண்பா, காய்ச்சல் அல்லது உடல் வலி இருந்தால் கவலைப்படாதீர்கள். நெற்றியில் ஈரத்துணி வைத்து, தண்ணீர் அல்லது ஓஆர்எஸ் குடியுங்கள், 24 மணி நேரத்தில் அருகிலுள்ள ஆஷா அல்லது ஆரம்ப சுகாதார நிலையத்தில் இலவச மலேரியா பரிசோதனை செய்யுங்கள்."
                )
            else:
                answer_parts.append(
                    "Take it easy, friend — put a cool damp cloth on your forehead, sip plenty of water or ORS, and visit your nearest ASHA or Primary Health Centre within 24 hours for a quick free malaria test. How long have you been having this fever?"
                )
    elif intent == "patient_summary":
        active_case = state.get("active_case_info") or {}
        db: Session | None = state.get("db")
        abha_id = state.get("abha_id")

        if lang == "te":
            answer_parts.append("మీ ప్రస్తుత మలేరియా చికిత్స మరియు హెల్త్ వాల్ట్ రిపోర్టుల సారాంశం ఇదిగో:")
        elif lang == "hi":
            answer_parts.append("यहाँ आपके सक्रिय मलेरिया उपचार और हेल्थ वॉल्ट रिपोर्ट्स का सारांश है:")
        else:
            answer_parts.append("Here is a clean summary of your active malaria care and Health Vault reports:")

        if active_case:
            cname = active_case.get("patient_name") or "Patient"
            cuid = active_case.get("case_uid") or ""
            species = active_case.get("species") or "Malaria"
            cstate = active_case.get("clinical_state") or "Active"
            regimen = active_case.get("regimen_name") or ""
            pq_done = active_case.get("pq_days_completed", 0)
            pq_total = active_case.get("pq_total_days", 0)
            case_line = f"{cname} ({cuid}): {species}, status {cstate}."
            if regimen:
                case_line += f" Regimen: {regimen}"
                if pq_total:
                    case_line += f" (Primaquine {pq_done}/{pq_total} days)"
                case_line += "."
            answer_parts.append(case_line)

        vault_summaries: list[str] = []
        if db is not None and abha_id:
            vault_docs = (
                db.query(CitizenDocument)
                .filter(CitizenDocument.abha_id == abha_id)
                .order_by(CitizenDocument.created_at.desc())
                .limit(5)
                .all()
            )
            for d in vault_docs:
                title = _strip_ai_slop(d.title or "Uploaded Report")
                folder = _strip_ai_slop(d.folder or "Health Vault")
                risk = d.ai_risk_level or "Low"
                summary_txt = _strip_ai_slop(d.ai_summary or "")
                entry = f"{title} ({folder}, {risk} risk)"
                if summary_txt:
                    entry += f": {summary_txt}"
                vault_summaries.append(entry)

        if vault_summaries:
            answer_parts.extend(vault_summaries)
        elif patient_snapshot:
            clean_snap = _strip_ai_slop(patient_snapshot)
            if clean_snap:
                answer_parts.append(clean_snap)
        elif not active_case:
            if lang == "te":
                answer_parts.append(
                    "ప్రస్తుతం మీ ఖాతాలో అప్‌లోడ్ చేసిన రిపోర్టులు కనిపించలేదు. దయచేసి హెల్త్ వాల్ట్‌లో మీ రిపోర్ట్ అప్‌లోడ్ చేయండి."
                )
            elif lang == "hi":
                answer_parts.append(
                    "अभी आपके खाते में कोई अपलोड की गई रिपोर्ट नहीं मिली। कृपया हेल्थ वॉल्ट में अपनी रिपोर्ट अपलोड करें।"
                )
            else:
                answer_parts.append(
                    "No uploaded reports were found in your Health Vault yet. You can upload a lab report or prescription anytime in Health Vault."
                )

        if prescription.get("applicable"):
            answer_parts.append(
                f"Recommended ICMR Regimen ({risk_metrics.get('risk_level', 'Moderate')} Risk): "
                f"{prescription.get('regimen')}. {prescription.get('dosage_summary')}"
            )
    else:
        # Try Qwen SLM first when enabled; fall back cleanly to empathetic deterministic synthesis
        llm_res = _try_neural_llm_reply(
            query=query,
            lang=lang,
            hits=hits,
            risk_metrics=risk_metrics,
            history=history,
            intent=intent,
        )
        if llm_res:
            raw_reply = llm_res.get("answer") or llm_res.get("reply") or llm_res.get("text") or ""
            cleaned_llm = _strip_ai_slop(str(raw_reply))
            if cleaned_llm:
                answer_parts.append(cleaned_llm)
                raw_spoken = llm_res.get("spoken_text")
                if raw_spoken:
                    llm_spoken_override = _strip_ai_slop(str(raw_spoken))

        if not answer_parts:
            ack = _empathy_ack_prefix(lang, query_low, intent)
            if ack:
                answer_parts.append(ack)

            if patient_snapshot and any(
                w in query_low for w in ("my", "me", "report", "vault", "case", "abha", "status", "summary")
            ):
                clean_snap = _strip_ai_slop(patient_snapshot)
                if clean_snap:
                    answer_parts.append(clean_snap)

            if any(
                w in query_low
                for w in ("how many", "count", "stat", "live", "district", "asr", "total", "stock", "alert")
            ) and not state.get("abha_id"):
                answer_parts.append(
                    f"Live surveillance shows {live_stats.get('total_cases', 0)} total cases "
                    f"({live_stats.get('asr_cases', 0)} in ASR District; "
                    f"{live_stats.get('pf_cases', 0)} Pf, {live_stats.get('pv_cases', 0)} Pv), "
                    f"{live_stats.get('active_rrt_alerts', 0)} active RRT alerts, "
                    f"{live_stats.get('responses_137_completed', 0)} of {live_stats.get('responses_137_total', 0)} 1-3-7 responses completed, "
                    f"and {live_stats.get('low_stock_items', 0)} low-stock items."
                )

            if prescription.get("applicable"):
                answer_parts.append(
                    f"Recommended ICMR Regimen ({risk_metrics.get('risk_level', 'Moderate')} Risk): "
                    f"{prescription.get('regimen')}. {prescription.get('dosage_summary')}"
                )

            if hits:
                top_prose = _clean_chunk_for_prose(hits[0][0].text, max_chars=360)
                if top_prose:
                    answer_parts.append(top_prose)
                if len(hits) > 1:
                    sec_prose = _clean_chunk_for_prose(hits[1][0].text, max_chars=220)
                    if sec_prose and sec_prose not in top_prose:
                        answer_parts.append(sec_prose)
            elif not answer_parts:
                answer_parts.append(
                    "I am here to help you. Please ask me about malaria symptoms, your Health Vault reports, "
                    "or ICMR treatment guidance."
                )

    answer = _strip_ai_slop("\n\n".join(p for p in answer_parts if p).strip())

    # Warm, concise spoken_text in requested lang_code (en / te / hi)
    spoken_text = llm_spoken_override or _synthesize_spoken_text(
        lang=lang,
        intent=intent,
        query_low=query_low,
        client_action=client_action,
        db_action_result=db_action_result,
        prescription=prescription,
        risk_metrics=risk_metrics,
        answer=answer,
    )
    spoken_text = humanize_text_for_speech(_strip_ai_slop(spoken_text), lang=lang)

    sources = [
        {
            "folder": ch.folder,
            "file": ch.file,
            "section": ch.section,
            "score": score,
            "snippet": ch.text[:220] + ("..." if len(ch.text) > 220 else ""),
        }
        for ch, score in hits
    ]

    return {
        "answer": answer,
        "spoken_text": spoken_text,
        "sources": sources,
        "nodes_executed": nodes,
    }


node_clinical_synthesizer = node_sovereign_voice_synth


def _synthesize_spoken_text(
    *,
    lang: str,
    intent: str,
    query_low: str = "",
    client_action: dict[str, Any] | None,
    db_action_result: str,
    prescription: dict[str, Any],
    risk_metrics: dict[str, Any],
    answer: str,
) -> str:
    if intent in {"navigation", "theme_toggle", "language_switch", "helpline"} and client_action:
        return _polite_action_confirmation(lang, client_action)

    ack = _empathy_ack_prefix(lang, query_low, intent)

    if intent == "off_topic_redirect":
        if lang == "te":
            return "నేను మీ మలేరియా ఆరోగ్యం, రిపోర్టులు మరియు చికిత్సలో సహాయం చేయడానికి మాత్రమే ఇక్కడ ఉన్నాను."
        if lang == "hi":
            return "मैं केवल आपके मलेरिया स्वास्थ्य, जांच रिपोर्ट और उपचार में मदद करने के लिए यहाँ हूँ।"
        return "I am dedicated strictly to your malaria care, test results, and health navigation."

    if intent in {"barge_in", "friend_thanks", "friend_better", "friend_worried", "friend_diet"}:
        return answer

    if lang == "ta" and intent in {"greeting", "report_fever"}:
        return answer

    if lang == "te":
        if intent == "greeting":
            return answer
        if intent == "log_dose":
            return (
                "మీ మందుల మోతాదు నమోదు చేయబడింది. మీరు సమయానికి మందు వేసుకోవడం చాలా మంచిది, పూర్తి కోర్సును కొనసాగించండి."
                if db_action_result
                else "మీరు మందు వేసుకోవడం చాలా మంచిది. పూర్తి కోర్సును క్రమం తప్పకుండా కొనసాగించండి."
            )
        if intent == "report_fever":
            return f"{ack} {answer}".strip() if ack else answer
        if prescription.get("applicable"):
            return f"మీ రిపోర్ట్ ప్రకారం సిఫార్సు చేసిన చికిత్స: {prescription.get('regimen')}."
        first_sent = answer.split(".")[0][:180]
        return f"{ack} {first_sent}.".strip() if ack else f"{first_sent}."

    if lang == "hi":
        if intent == "greeting":
            return answer
        if intent == "log_dose":
            return (
                "आपकी दवा की खुराक दर्ज कर ली गई है। समय पर दवा लेना बहुत अच्छा है, कृपया पूरा कोर्स पूरा करें।"
                if db_action_result
                else "समय पर दवा लेना बहुत अच्छा कदम है। कृपया पूरा कोर्स समय पर पूरा करें।"
            )
        if intent == "report_fever":
            return f"{ack} {answer}".strip() if ack else answer
        if prescription.get("applicable"):
            return f"आपकी रिपोर्ट के अनुसार अनुशंसित उपचार: {prescription.get('regimen')}।"
        first_sent = answer.split(".")[0][:180]
        return f"{ack} {first_sent}.".strip() if ack else f"{first_sent}."

    # Default English
    if intent == "greeting":
        return answer
    if intent == "log_dose":
        return (
            f"{db_action_result} Well done on taking your medicine on time."
            if db_action_result
            else "Well done on taking your medicine on time. Completing the full course protects you from relapse."
        )
    if intent == "report_fever":
        return f"{ack} {answer}".strip() if ack else answer
    if prescription.get("applicable"):
        return f"From your report, we should take good care of this: {prescription.get('regimen')}. {prescription.get('dosage_summary')}"
    first_sent = answer.splitlines()[0][:240]
    return first_sent


def _build_compiled_graph():
    builder = StateGraph(AgentState)
    builder.add_node("intent_router", node_intent_router)
    builder.add_node("patient_context", node_patient_context)
    builder.add_node("hybrid_embeddings", node_hybrid_embeddings)
    builder.add_node("wired_graph_transfer", node_wired_graph_transfer)
    builder.add_node("clinical_metrics_rx", node_clinical_metrics_rx)
    builder.add_node("sovereign_voice_synth", node_sovereign_voice_synth)

    builder.set_entry_point("intent_router")
    builder.add_edge("intent_router", "patient_context")
    builder.add_edge("patient_context", "hybrid_embeddings")
    builder.add_edge("hybrid_embeddings", "wired_graph_transfer")
    builder.add_edge("wired_graph_transfer", "clinical_metrics_rx")
    builder.add_edge("clinical_metrics_rx", "sovereign_voice_synth")
    builder.add_edge("sovereign_voice_synth", END)
    return builder.compile()


COMPILED_GRAPH = _build_compiled_graph()


def run_langgraph_agent(
    *,
    query: str,
    db: Session,
    index: SovereignEmbeddingIndex,
    patient_chunks: list[SemanticChunk],
    patient_snapshot: str | None,
    live_stats: dict[str, Any],
    top_k: int = 4,
    abha_id: str | None = None,
    patient_name: str | None = None,
    doc_id: int | None = None,
    lang_code: str = "en",
    role: str = "citizen",
    current_screen: str = "",
    disease: str | None = None,
    history: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute the 6-node LangGraph StateGraph and return structured clinical + voice response."""
    final_state = COMPILED_GRAPH.invoke(
        {
            "query": query,
            "top_k": top_k,
            "abha_id": abha_id,
            "patient_name": patient_name,
            "doc_id": doc_id,
            "lang_code": lang_code,
            "role": role,
            "current_screen": current_screen,
            "disease": disease,
            "history": history or [],
            "db": db,
            "index": index,
            "patient_chunks": patient_chunks,
            "patient_snapshot": patient_snapshot,
            "live_stats": live_stats,
            "nodes_executed": [],
        }
    )

    return {
        "answer": final_state.get("answer", ""),
        "spoken_text": final_state.get("spoken_text", ""),
        "intent": final_state.get("intent", "clinical_qa"),
        "client_action": final_state.get("client_action"),
        "lang_code": final_state.get("lang_code", lang_code),
        "risk_metrics": final_state.get("risk_metrics", {}),
        "prescription": final_state.get("prescription", {}),
        "what_should_be_done": final_state.get("what_should_be_done", []),
        "sources": final_state.get("sources", []),
        "live_stats": live_stats,
        "graph_trace": {
            "nodes_executed": final_state.get("nodes_executed", []),
            "wired_hops": len(final_state.get("hop_trace", [])),
            "linked_topics": final_state.get("linked_topics", []),
            "graph_edges": final_state.get("graph_edges", {}),
        },
    }
