from app.config import settings
from app.schemas import CDSSRecommendation


def compute_icmr_regimen(
    *,
    age_years: float,
    weight_kg: float,
    pregnant: bool,
    pregnancy_trimester: int,
    g6pd_deficient: bool,
    severe_danger_signs: bool,
    state: str,
    species: str,
) -> CDSSRecommendation:
    """
    Implements ICMR-NIMR / NCVBDC National Drug Policy on Malaria (India):
    - Mandatory parasitological confirmation (EDCT)
    - Severe Malaria danger signs -> halt oral dosing, urgent IV/IM Artesunate referral
    - P. vivax -> Chloroquine 3d (10/10/5 mg/kg) + Primaquine 14d (0.25 mg/kg/day)
    - P. falciparum -> AS-SP (Rest of India) or ACT-AL (NE States) + Day-2 PQ (0.75 mg/kg)
    - Pregnancy 1st trimester Pf -> Quinine; 2nd/3rd trimester -> ACT
    - Primaquine contraindicated in infants (<1 yr), pregnancy, and G6PD deficiency
    """
    if species == "Negative":
        return CDSSRecommendation(
            regimen_name="No Antimalarial (Fever Negative)",
            regimen_notes=(
                "Parasitological test negative. Presumptive Chloroquine stopped per EDCT policy. "
                "Log in IHIP Monthly Suspects Tested Form and evaluate other fever causes."
            ),
            primaquine_blocked=False,
            primaquine_block_reason="",
            pq_total_days=0,
            is_emergency_referral=False,
        )

    if severe_danger_signs:
        artesunate_mg = round(weight_kg * 2.4, 1)
        return CDSSRecommendation(
            regimen_name="URGENT REFERRAL: Parenteral Artesunate IV/IM",
            regimen_notes=(
                f"Severe malaria danger signs present. Halt oral dosing immediately. "
                f"Administer Artesunate {artesunate_mg} mg (2.4 mg/kg) IV/IM at 0h, 12h, 24h, "
                f"then daily for >=3 days at FRU/District Hospital."
            ),
            primaquine_blocked=True,
            primaquine_block_reason="Severe malaria emergency referral — defer oral Primaquine.",
            pq_total_days=0,
            is_emergency_referral=True,
        )

    pq_block_reasons: list[str] = []
    if age_years < 1.0:
        pq_block_reasons.append("Infant (<1 year)")
    if pregnant:
        pq_block_reasons.append("Pregnant woman")
    if g6pd_deficient:
        pq_block_reasons.append("G6PD deficiency")
    pq_blocked = len(pq_block_reasons) > 0
    pq_reason = ", ".join(pq_block_reasons)

    if species == "P. vivax":
        cq_d1 = round(weight_kg * 10.0, 1)
        cq_d3 = round(weight_kg * 5.0, 1)
        pq_daily = round(weight_kg * 0.25, 1)
        if pq_blocked:
            return CDSSRecommendation(
                regimen_name="Chloroquine 3-Day Course (Primaquine Contraindicated)",
                regimen_notes=(
                    f"Chloroquine: {cq_d1} mg Day 1, {cq_d1} mg Day 2, {cq_d3} mg Day 3. "
                    f"HOLD Primaquine due to: {pq_reason}. Monitor closely for relapse."
                ),
                primaquine_blocked=True,
                primaquine_block_reason=f"Contraindicated: {pq_reason}",
                pq_total_days=0,
                is_emergency_referral=False,
            )
        return CDSSRecommendation(
            regimen_name="Chloroquine (3d) + Primaquine (14d Radical Cure)",
            regimen_notes=(
                f"Chloroquine: {cq_d1} mg (D1), {cq_d1} mg (D2), {cq_d3} mg (D3). "
                f"Primaquine: {pq_daily} mg/day (0.25 mg/kg) for 14 days. Schedule 14-day ASHA follow-up."
            ),
            primaquine_blocked=False,
            primaquine_block_reason="",
            pq_total_days=14,
            is_emergency_referral=False,
        )

    # P. falciparum or Mixed
    is_ne_state = state in settings.ne_states
    if pregnant and pregnancy_trimester == 1:
        quinine_mg = round(weight_kg * 10.0, 1)
        return CDSSRecommendation(
            regimen_name="Oral Quinine (1st Trimester Pregnancy Pf/Mixed)",
            regimen_notes=(
                f"1st Trimester pregnancy: Oral Quinine {quinine_mg} mg (10 mg/kg) TID for 7 days "
                f"(+ Clindamycin if available). Avoid ACT-AL and Primaquine in 1st trimester."
            ),
            primaquine_blocked=True,
            primaquine_block_reason="Contraindicated: Pregnant woman",
            pq_total_days=0,
            is_emergency_referral=False,
        )

    if is_ne_state:
        if weight_kg < 5.0:
            act_label = "AS-SP / Pediatric Alternative (Avoid ACT-AL <5 kg)"
            act_detail = "Child <5 kg: avoid ACT-AL; consult PHC Medical Officer for weight-adjusted dosing."
        else:
            act_label = "ACT-AL (Artemether-Lumefantrine — NE States)"
            act_detail = "North-Eastern State protocol: Co-formulated Artemether-Lumefantrine twice daily for 3 days."
    else:
        as_mg = round(weight_kg * 4.0, 1)
        s_mg = round(weight_kg * 25.0, 1)
        p_mg = round(weight_kg * 1.25, 1)
        act_label = "ACT (AS-SP: Artesunate + Sulfadoxine-Pyrimethamine)"
        act_detail = (
            f"Artesunate {as_mg} mg/day (4 mg/kg) x 3 days + "
            f"SP ({s_mg} mg / {p_mg} mg) single dose on Day 1."
        )

    if species == "Mixed":
        if pq_blocked:
            return CDSSRecommendation(
                regimen_name=f"{act_label} (Mixed Infection — PQ Held)",
                regimen_notes=f"{act_detail} HOLD 14-day Primaquine due to: {pq_reason}.",
                primaquine_blocked=True,
                primaquine_block_reason=f"Contraindicated: {pq_reason}",
                pq_total_days=0,
                is_emergency_referral=False,
            )
        pq_daily = round(weight_kg * 0.25, 1)
        return CDSSRecommendation(
            regimen_name=f"{act_label} + Primaquine 14d (Mixed Pf+Pv)",
            regimen_notes=f"{act_detail} Plus Primaquine {pq_daily} mg/day x 14 days for Pv hypnozoites.",
            primaquine_blocked=False,
            primaquine_block_reason="",
            pq_total_days=14,
            is_emergency_referral=False,
        )

    # Uncomplicated P. falciparum
    if pq_blocked:
        return CDSSRecommendation(
            regimen_name=f"{act_label} (Day-2 PQ Contraindicated)",
            regimen_notes=f"{act_detail} HOLD Day-2 gametocidal Primaquine due to: {pq_reason}.",
            primaquine_blocked=True,
            primaquine_block_reason=f"Contraindicated: {pq_reason}",
            pq_total_days=0,
            is_emergency_referral=False,
        )

    pq_gametocidal = round(weight_kg * 0.75, 1)
    return CDSSRecommendation(
        regimen_name=f"{act_label} + Day-2 Primaquine",
        regimen_notes=(
            f"{act_detail} Plus single-dose Primaquine {pq_gametocidal} mg (0.75 mg/kg) on Day 2 "
            f"to interrupt transmission."
        ),
        primaquine_blocked=False,
        primaquine_block_reason="",
        pq_total_days=1,
        is_emergency_referral=False,
    )


def generate_care_plan_steps(
    *,
    species: str,
    regimen_name: str,
    primaquine_blocked: bool,
    severe_danger_signs: bool,
) -> list[dict]:
    """Generate structured ICMR-NCVBDC care plan steps for a patient case."""
    if species == "Negative":
        return [
            {
                "day_label": "Day 1",
                "title": "EDCT Negative — Fever Evaluation",
                "instructions": "Malaria ruled out by RDT/Microscopy. No antimalarial dispensed; monitor fever and evaluate alternative causes.",
                "category": "Diagnostic",
            },
            {
                "day_label": "Day 7",
                "title": "Week 1 Fever Follow-Up",
                "instructions": "ASHA/ANM to confirm fever resolution and update IHIP Monthly Suspects denominator.",
                "category": "Follow-Up",
            },
        ]

    if severe_danger_signs:
        return [
            {
                "day_label": "Hour 0–24",
                "title": "Urgent FRU / Hospital Parenteral Artesunate",
                "instructions": f"{regimen_name}. Refer via 108 ambulance immediately; administer IV/IM Artesunate at 0h, 12h, 24h.",
                "category": "Referral",
            },
            {
                "day_label": "Day 2–3",
                "title": "Stabilization & Oral ACT Switch",
                "instructions": "Once patient tolerates oral intake after >=24h parenteral therapy, complete full 3-day oral ACT course.",
                "category": "Medication",
            },
            {
                "day_label": "Day 7",
                "title": "Post-Discharge Weekly Assessment",
                "instructions": "PHC MO / ANM review of hemoglobin, renal recovery, and household LLIN compliance.",
                "category": "Follow-Up",
            },
        ]

    if species == "P. vivax":
        steps = [
            {
                "day_label": "Day 1–3",
                "title": "Chloroquine 3-Day Course (10/10/5 mg/kg)",
                "instructions": f"Administer weight-based Chloroquine under supervision. Regimen: {regimen_name}.",
                "category": "Medication",
            },
            {
                "day_label": "Day 1–14",
                "title": "Primaquine 14-Day Radical Cure" if not primaquine_blocked else "Primaquine Held (Contraindicated)",
                "instructions": (
                    "Daily ASHA home visit to ensure 14-day Primaquine (0.25 mg/kg) adherence and check for dark urine/hemolysis."
                    if not primaquine_blocked
                    else "Primaquine is strictly contraindicated (Infant / Pregnancy / G6PD). Monitor closely for relapse."
                ),
                "category": "Medication",
            },
            {
                "day_label": "Day 3 (72h)",
                "title": "72-Hour Fever & Parasite Clearance Check",
                "instructions": "Verify fever resolution; escalate to PHC MO if fever persists beyond 72 hours.",
                "category": "Follow-Up",
            },
            {
                "day_label": "Week 2",
                "title": "Weekly State & Household LLIN Verification",
                "instructions": "Confirm radical cure completion, LLIN bed-net usage, and log Week 2 clinical state.",
                "category": "Vector Prevention",
            },
        ]
        return steps

    # P. falciparum or Mixed
    steps = [
        {
            "day_label": "Day 1–3",
            "title": "Complete 3-Day ACT Course",
            "instructions": f"{regimen_name}. Ensure all 3 days of ACT doses are taken after food.",
            "category": "Medication",
        },
        {
            "day_label": "Day 2",
            "title": "Gametocidal Primaquine" if not primaquine_blocked else "Primaquine Held (Contraindicated)",
            "instructions": (
                "Administer single-dose Primaquine (0.75 mg/kg) on Day 2 to block mosquito transmission."
                if not primaquine_blocked
                else "Hold Primaquine due to pregnancy/infant/G6PD contraindication."
            ),
            "category": "Medication",
        },
        {
            "day_label": "Day 3 (72h)",
            "title": "72-Hour Treatment Failure Check",
            "instructions": "Check temperature & symptoms; if persistent, escalate to PHC MO for Oral Quinine + Doxycycline/Clindamycin.",
            "category": "Follow-Up",
        },
        {
            "day_label": "Week 1–2",
            "title": "Microscopy Confirmation & Foci Vector Control",
            "instructions": "Complete M2 slide verification, verify LLIN usage & IRS spraying, and log Weekly Report.",
            "category": "Vector Prevention",
        },
    ]
    return steps
