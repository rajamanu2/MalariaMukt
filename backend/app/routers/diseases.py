"""Multi-disease NCVBDC & IDSP Disease Catalog endpoint."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(prefix="/api/diseases", tags=["NCVBDC & IDSP Disease Catalog"])

DISEASE_CATALOG: list[dict[str, str]] = [
    {
        "code": "malaria",
        "name": "Malaria",
        "category": "Mosquito-Borne (NCVBDC)",
        "vector": "Anopheles mosquito (An. fluviatilis, An. culicifacies — night-biting)",
        "key_symptoms": "Paroxysmal fever with chills and rigors, profuse sweating, headache, anemia, splenomegaly",
        "diagnostic_test": "Bivalent RDT (Pf/Pv) & Microscopy blood smear within 24 hours",
        "primary_treatment": "P. vivax: Chloroquine 3d + Primaquine 14d; P. falciparum: ACT-SP 3d + Day-2 PQ (ACT-AL in NE states); Severe: IV Artesunate",
        "danger_signs": "Impaired consciousness, convulsions, severe anemia, jaundice, respiratory distress, dark urine, inability to drink",
        "program": "NCVBDC — National Framework for Malaria Elimination (NFME)",
    },
    {
        "code": "dengue",
        "name": "Dengue",
        "category": "Mosquito-Borne (NCVBDC)",
        "vector": "Aedes aegypti & Aedes albopictus (day-biting, clean water containers)",
        "key_symptoms": "Sudden high-grade fever, retro-orbital headache, severe myalgia/arthralgia, rash, falling platelets, rising hematocrit",
        "diagnostic_test": "NS1 Antigen ELISA (Days 1–5); Dengue IgM MAC-ELISA (>Day 5); serial CBC/HCT/Platelets",
        "primary_treatment": "Paracetamol ONLY + generous oral fluids (ORS/coconut water) or isotonic IV crystalloids. STRICTLY NO NSAIDs/Aspirin.",
        "danger_signs": "Severe abdominal pain, persistent vomiting, mucosal bleeding, lethargy/restlessness, fluid accumulation, rising HCT with rapid platelet drop",
        "program": "NCVBDC — National Dengue Control Programme",
    },
    {
        "code": "chikungunya",
        "name": "Chikungunya",
        "category": "Mosquito-Borne (NCVBDC)",
        "vector": "Aedes aegypti & Aedes albopictus (day-biting)",
        "key_symptoms": "Sudden high fever with severe symmetric debilitating polyarthralgia (wrists, ankles, fingers), maculopapular rash, myalgia",
        "diagnostic_test": "RT-PCR (Days 1–5); Chikungunya IgM ELISA (>Day 5); rule out Dengue co-infection",
        "primary_treatment": "Supportive care: rest, oral hydration, Paracetamol; avoid NSAIDs/Aspirin until Dengue is definitively excluded",
        "danger_signs": "Persistent vomiting, hypotension, bleeding manifestations, neurological signs, or severe neonatal/elderly decompensation",
        "program": "NCVBDC — National Chikungunya Control Programme",
    },
    {
        "code": "yellow_fever",
        "name": "Yellow Fever",
        "category": "Mosquito-Borne (MoHFW / IHR Quarantine)",
        "vector": "Aedes & Haemagogus mosquitoes (NOT endemic in India; endemic in Sub-Saharan Africa & Tropical South America)",
        "key_symptoms": "Acute fever, chills, severe backache, nausea; toxic phase (15%) causes jaundice, dark urine, and hemorrhagic bleeding",
        "diagnostic_test": "RT-PCR (early phase) / IgM ELISA at ICMR-NIV; mandatory ICVP Yellow Card check at Indian ports of entry (valid 10 days after 17D vaccine)",
        "primary_treatment": "Supportive ICU care, mosquito-proof isolation, immediate DSO/MoHFW notification; no specific antiviral; avoid NSAIDs/Aspirin",
        "danger_signs": "Jaundice (yellow eyes/skin), coffee-ground hematemesis, melena, epistaxis, oliguria/anuria (renal failure), shock",
        "program": "MoHFW / International Health Regulations (IHR 2005)",
    },
    {
        "code": "je_aes",
        "name": "Japanese Encephalitis (JE/AES)",
        "category": "Mosquito-Borne (NCVBDC)",
        "vector": "Culex tritaeniorhynchus & Culex vishnui (flooded paddy fields; pigs/wading birds amplifying hosts)",
        "key_symptoms": "Acute onset of fever with altered sensorium (confusion, disorientation, coma) and/or new onset seizures",
        "diagnostic_test": "JE-specific IgM ELISA in CSF (preferred) or serum at Sentinel Surveillance Hospitals / VRDL",
        "primary_treatment": "Urgent ICU referral via 108 Ambulance, airway stabilization, IV Lorazepam/Midazolam for seizures, supportive neuro-critical care; UIP JE vaccine (2 doses)",
        "danger_signs": "Altered sensorium, GCS drop, recurrent convulsions, neck stiffness, abnormal posturing, respiratory distress",
        "program": "NCVBDC & UIP — National Programme for Prevention and Control of JE/AES",
    },
    {
        "code": "lymphatic_filariasis",
        "name": "Lymphatic Filariasis",
        "category": "Mosquito-Borne (NCVBDC)",
        "vector": "Culex quinquefasciatus (polluted drains) & Mansonia mosquitoes",
        "key_symptoms": "Acute painful swollen lymph nodes/limbs (ADL attacks), chronic lymphedema (elephantiasis), hydrocele",
        "diagnostic_test": "Night blood smear (8:30 PM – 12:00 midnight) for microfilariae or Filariasis Test Strip (FTS) rapid antigen test",
        "primary_treatment": "Annual MDA (DEC + Albendazole or triple-drug IDA); MMDP daily limb hygiene/washing, elevation, and free hydrocele surgery",
        "danger_signs": "High fever with rapidly spreading red, warm, painful swollen limb (acute adenolymphangitis / secondary cellulitis)",
        "program": "NCVBDC — Elimination of Lymphatic Filariasis (ELF)",
    },
    {
        "code": "kala_azar",
        "name": "Kala-Azar",
        "category": "Vector-Borne / Sandfly (NCVBDC)",
        "vector": "Phlebotomus argentipes (Sandfly — damp mud-wall cracks & cattle sheds)",
        "key_symptoms": "Prolonged fever >2 weeks not responding to antimalarials/antibiotics, splenomegaly, weight loss, anemia, skin darkening",
        "diagnostic_test": "rK39 Rapid Diagnostic Test (RDT) at PHC/CHC level",
        "primary_treatment": "Single-dose IV Liposomal Amphotericin B (L-AmB 10 mg/kg) first-line; IRS with Synthetic Pyrethroid on lower walls up to 6 ft",
        "danger_signs": "Severe anemia, spontaneous bleeding, severe malnutrition, persistent high fever with massive splenomegaly, co-infection",
        "program": "NCVBDC — National Kala-Azar Elimination Programme",
    },
    {
        "code": "zika",
        "name": "Zika",
        "category": "Mosquito-Borne (ICMR / NCVBDC)",
        "vector": "Aedes aegypti & Aedes albopictus (also vertical mother-to-fetus and sexual transmission)",
        "key_symptoms": "Mild fever, pruritic maculopapular rash, non-purulent conjunctivitis (red eyes), arthralgia, malaise",
        "diagnostic_test": "Zika RT-PCR (blood/urine within 7 days) via ICMR-NIV / VRDL; priority testing for pregnant women in clusters",
        "primary_treatment": "Supportive care (rest, fluids, Paracetamol only); strict mosquito protection & serial ultrasound monitoring in pregnancy",
        "danger_signs": "Infection during pregnancy (risk of fetal microcephaly / Congenital Zika Syndrome), ascending limb weakness (Guillain-Barré Syndrome)",
        "program": "ICMR / MoHFW / IDSP Zika Surveillance Protocol",
    },
    {
        "code": "diarrhea_add",
        "name": "Diarrhea (ADD)",
        "category": "Waterborne / Monsoon (IDSP / ICMR-NICED)",
        "vector": "Contaminated drinking water & food (fecal-oral route; monsoon stream/well runoff)",
        "key_symptoms": ">=3 loose watery stools in 24 hours, thirst, sunken eyes, dry mouth, vomiting, rice-water stools (suspected Cholera)",
        "diagnostic_test": "Clinical WHO dehydration grading (Plan A/B/C); stool culture or Cholera RDT in outbreak clusters",
        "primary_treatment": "Low-osmolarity ORS (1 packet in 1L clean water) + Oral Zinc 14 days (10mg 2–6m, 20mg 6m–5y); Plan C: IV Ringer's Lactate 100 mL/kg; water chlorination",
        "danger_signs": "Lethargy/unconsciousness, unable to drink, sunken eyes, skin pinch >2s, blood in stool, no urine >6h, persistent vomiting",
        "program": "MoHFW Stop Diarrhoea Campaign / IDSP / ICMR-NICED",
    },
]

DISEASE_BY_NAME: dict[str, dict[str, str]] = {
    d["name"].lower(): d for d in DISEASE_CATALOG
}


@router.get("")
def list_diseases():
    """Return the 9 supported NCVBDC & IDSP vector-borne and monsoon/waterborne diseases."""
    return {
        "total": len(DISEASE_CATALOG),
        "diseases": DISEASE_CATALOG,
    }
