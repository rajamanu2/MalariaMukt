"""12-Point Monthly District Review (Sec. 8F) & Corrective-Action Tracker endpoints."""

from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    CaseResponse137,
    CorrectiveAction,
    FieldInspection,
    HouseholdRegister,
    LogisticsIndent,
    MalariaCase,
    PhcMicroplan,
    UrgentEscalation,
    VectorControlLog,
    utcnow,
)
from app.schemas import (
    CorrectiveActionCreate,
    CorrectiveActionOut,
    CorrectiveActionUpdate,
)

router = APIRouter(prefix="/api/governance", tags=["12-Point Monthly Review & Governance"])


def _status_flag(ok: bool, warn: bool = False) -> str:
    if ok:
        return "On Track"
    return "Needs Attention" if warn else "Action Required"


@router.get("/monthly-review")
def get_monthly_review(
    district: str = "Alluri Sitharama Raju",
    db: Session = Depends(get_db),
):
    """Compute the mandatory 12-point monthly district review agenda (Sec. 8F) from live DB."""
    cases = db.query(MalariaCase).filter(MalariaCase.district == district).all()
    positives = [c for c in cases if c.species != "Negative"]
    pf_cases = [c for c in positives if c.species == "P. falciparum"]
    pv_cases = [c for c in positives if c.species == "P. vivax"]
    mixed_cases = [c for c in positives if c.species == "Mixed"]

    total_tested = len(cases)
    total_positives = len(positives)
    tpr_pct = round((total_positives / total_tested) * 100.0, 1) if total_tested else 0.0
    pf_pct = round((len(pf_cases) / total_positives) * 100.0, 1) if total_positives else 0.0
    pv_pct = round((len(pv_cases) / total_positives) * 100.0, 1) if total_positives else 0.0

    # PHC-wise case breakdown
    phc_counts: dict[str, dict[str, int]] = {}
    for c in cases:
        phc_key = f"{c.block} PHC" if not c.block.endswith("PHC") else c.block
        entry = phc_counts.setdefault(phc_key, {"tested": 0, "positive": 0, "pf": 0, "pv": 0})
        entry["tested"] += 1
        if c.species != "Negative":
            entry["positive"] += 1
            if c.species == "P. falciparum":
                entry["pf"] += 1
            elif c.species == "P. vivax":
                entry["pv"] += 1

    # Severe malaria & deaths
    escalations = db.query(UrgentEscalation).filter(UrgentEscalation.district == district).all()
    severe_count = sum(1 for e in escalations if e.severity == "Severe Malaria") + sum(
        1 for c in cases if c.severe_danger_signs
    )
    death_count = sum(1 for e in escalations if e.severity == "Malaria Death")
    cluster_count = sum(1 for e in escalations if e.severity == "Unusual Cluster")

    # 1-3-7 Timeliness
    case_ids = {c.id for c in cases}
    responses_137 = (
        db.query(CaseResponse137).filter(CaseResponse137.case_id.in_(case_ids)).all()
        if case_ids
        else []
    )
    d1_ok = sum(1 for r in responses_137 if r.day1_within_sla)
    d3_ok = sum(1 for r in responses_137 if r.day3_within_sla)
    d7_ok = sum(1 for r in responses_137 if r.day7_within_sla)
    total_137 = len(responses_137)
    sla_137_pct = round((d1_ok / total_137) * 100.0, 1) if total_137 else 100.0

    # LLIN & Households
    households = db.query(HouseholdRegister).filter(HouseholdRegister.district == district).all()
    total_hh = len(households)
    llin_verified = sum(1 for h in households if h.llin_sleeping_verified)
    llin_sleeping_pct = round((llin_verified / total_hh) * 100.0, 1) if total_hh else 0.0
    total_llin_distributed = sum(h.llin_distributed for h in households)
    missed_habitations = [
        f"{h.habitation} ({h.block})" for h in households if h.missed_habitation
    ]

    # IRS coverage from VC2 logs
    vc_logs = db.query(VectorControlLog).filter(VectorControlLog.district == district).all()
    irs_logs = [v for v in vc_logs if v.format_code == "VC2"]
    irs_avg_pct = (
        round(sum(v.coverage_pct for v in irs_logs) / len(irs_logs), 1)
        if irs_logs
        else 0.0
    )
    irs_rooms = sum(v.irs_rooms_sprayed for v in irs_logs)

    # High-risk villages from microplans
    microplans = db.query(PhcMicroplan).filter(PhcMicroplan.district == district).all()
    total_hr_villages = sum(m.high_risk_villages_count for m in microplans)
    priority_villages_sample = [
        f"{m.phc}: {m.priority_villages}" for m in microplans if m.priority_villages
    ]

    # Staff gaps & field inspections
    inspections = db.query(FieldInspection).filter(FieldInspection.district == district).all()
    critical_gap_insps = [i for i in inspections if i.status == "Critical Gap"]
    avg_insp_pct = (
        round(sum(i.compliance_pct for i in inspections) / len(inspections), 1)
        if inspections
        else 0.0
    )

    # Logistics & manpower indents
    indents = db.query(LogisticsIndent).filter(LogisticsIndent.district == district).all()
    pending_indents = [i for i in indents if i.status == "Pending"]
    critical_indents = [i for i in indents if i.urgency == "Critical"]
    manpower_indents = [i for i in indents if i.category == "Manpower Vacancy"]

    # Corrective actions
    actions = db.query(CorrectiveAction).filter(CorrectiveAction.district == district).all()
    open_actions = [a for a in actions if a.status == "Open"]
    in_progress_actions = [a for a in actions if a.status == "In Progress"]
    closed_actions = [a for a in actions if a.status == "Closed"]

    review_period = date.today().strftime("%B %Y")

    agenda_items = [
        {
            "point_number": 1,
            "title": "Previous Month Performance & Elimination Trend",
            "status": _status_flag(tpr_pct <= 15.0, warn=tpr_pct <= 35.0),
            "metric_summary": f"{total_positives} positives / {total_tested} tested (TPR {tpr_pct}%)",
            "details": {
                "total_cases_recorded": total_tested,
                "total_positives": total_positives,
                "test_positivity_rate_pct": tpr_pct,
                "microplans_active": sum(1 for m in microplans if m.status == "Active"),
            },
            "action_required": "Sustain fortnightly ACD in high-burden sub-centers and reconcile M1/M2 registers.",
        },
        {
            "point_number": 2,
            "title": "PHC-Wise Malaria Case Load",
            "status": _status_flag(len(phc_counts) > 0),
            "metric_summary": f"{len(phc_counts)} PHCs reporting; {total_positives} positive cases",
            "details": {"phc_breakdown": phc_counts},
            "action_required": "Focus RRT and supervisory visits on PHCs with >=2 indigenous cases.",
        },
        {
            "point_number": 3,
            "title": "Pf / Pv Species Split & Radical Treatment Compliance",
            "status": _status_flag(pf_pct < 70.0, warn=True),
            "metric_summary": f"Pf: {len(pf_cases)} ({pf_pct}%) | Pv: {len(pv_cases)} ({pv_pct}%) | Mixed: {len(mixed_cases)}",
            "details": {
                "pf_count": len(pf_cases),
                "pv_count": len(pv_cases),
                "mixed_count": len(mixed_cases),
                "pf_pct": pf_pct,
                "pv_pct": pv_pct,
            },
            "action_required": "Ensure Day-2 PQ for Pf and 14-day supervised PQ for Pv (excluding pregnant/G6PD).",
        },
        {
            "point_number": 4,
            "title": "Fever Testing & Active Surveillance Coverage",
            "status": _status_flag(len(missed_habitations) == 0, warn=len(missed_habitations) <= 2),
            "metric_summary": f"{total_tested} fever tests | {len(missed_habitations)} missed habitations",
            "details": {
                "fever_tests_logged": total_tested,
                "households_registered": total_hh,
                "missed_habitations": missed_habitations,
            },
            "action_required": "Deploy mobile fever teams to all missed remote tribal habitations immediately.",
        },
        {
            "point_number": 5,
            "title": "Severe Malaria Cases, Deaths & Unusual Clusters",
            "status": _status_flag(death_count == 0 and severe_count == 0, warn=death_count == 0),
            "metric_summary": f"Severe: {severe_count} | Deaths: {death_count} | Clusters: {cluster_count}",
            "details": {
                "severe_malaria_count": severe_count,
                "malaria_death_count": death_count,
                "unusual_cluster_count": cluster_count,
                "open_escalations": sum(1 for e in escalations if e.status != "Resolved"),
            },
            "action_required": "Verify IV Artesunate stock at all PHCs and complete death/severe audit within 48h.",
        },
        {
            "point_number": 6,
            "title": "1-3-7 Surveillance & Focus Response Timeliness",
            "status": _status_flag(sla_137_pct >= 90.0, warn=sla_137_pct >= 75.0),
            "metric_summary": f"Day-1 SLA: {sla_137_pct}% ({d1_ok}/{total_137}) | Day-3: {d3_ok} | Day-7: {d7_ok}",
            "details": {
                "tracked_cases": total_137,
                "day1_within_sla": d1_ok,
                "day3_within_sla": d3_ok,
                "day7_within_sla": d7_ok,
                "day1_sla_pct": sla_137_pct,
            },
            "action_required": "Close pending Day-3 case investigations and Day-7 50-household RACD screens.",
        },
        {
            "point_number": 7,
            "title": "LLIN Distribution & Actual Nocturnal Sleeping Verification",
            "status": _status_flag(llin_sleeping_pct >= 80.0, warn=llin_sleeping_pct >= 65.0),
            "metric_summary": f"{total_llin_distributed} nets distributed | Actual sleeping verified: {llin_sleeping_pct}%",
            "details": {
                "total_llin_distributed": total_llin_distributed,
                "verified_households": llin_verified,
                "total_households": total_hh,
                "actual_llin_sleeping_pct": llin_sleeping_pct,
            },
            "action_required": "Conduct evening LLIN sleeping checks per NCVBDC 26 Sept 2025 advisory.",
        },
        {
            "point_number": 8,
            "title": "IRS Round Coverage & Spray Quality",
            "status": _status_flag(irs_avg_pct >= 85.0, warn=irs_avg_pct >= 75.0),
            "metric_summary": f"Avg IRS coverage: {irs_avg_pct}% | {irs_rooms} rooms sprayed",
            "details": {
                "irs_logs_count": len(irs_logs),
                "average_irs_coverage_pct": irs_avg_pct,
                "total_rooms_sprayed": irs_rooms,
            },
            "action_required": "Schedule mop-up spraying for lock-houses and refusals to exceed 85% target.",
        },
        {
            "point_number": 9,
            "title": "High-Risk Forest-Fringe Villages & Microplan Readiness",
            "status": _status_flag(len(microplans) >= 5, warn=len(microplans) > 0),
            "metric_summary": f"{total_hr_villages} high-risk villages across {len(microplans)} PHC microplans",
            "details": {
                "microplans_count": len(microplans),
                "total_high_risk_villages": total_hr_villages,
                "priority_villages": priority_villages_sample,
            },
            "action_required": "Prioritize pre-monsoon IRS and larvicide release in forest-fringe perennial streams.",
        },
        {
            "point_number": 10,
            "title": "Staff Gaps & 9-Point Supervisory Inspection Findings",
            "status": _status_flag(len(critical_gap_insps) == 0, warn=len(critical_gap_insps) <= 1),
            "metric_summary": f"Avg compliance: {avg_insp_pct}% | Critical-gap PHCs: {len(critical_gap_insps)}",
            "details": {
                "inspections_count": len(inspections),
                "average_compliance_pct": avg_insp_pct,
                "critical_gap_count": len(critical_gap_insps),
                "manpower_vacancy_indents": len(manpower_indents),
            },
            "action_required": "Escalate contractual MPHW/LT vacancies to ITDA PO & DM&HO; mentor low-scoring SCs.",
        },
        {
            "point_number": 11,
            "title": "Logistics, Spray Equipment & Manpower Indents",
            "status": _status_flag(len(critical_indents) == 0, warn=len(pending_indents) <= 2),
            "metric_summary": f"{len(indents)} total indents | {len(pending_indents)} pending | {len(critical_indents)} critical",
            "details": {
                "total_indents": len(indents),
                "pending_indents": len(pending_indents),
                "critical_indents": len(critical_indents),
                "manpower_indents": len(manpower_indents),
            },
            "action_required": "Fast-track critical IRS insecticide and spray pump nozzle indents via DMO/DM&HO.",
        },
        {
            "point_number": 12,
            "title": "Corrective Actions Tracker (Previous & Current Month)",
            "status": _status_flag(len(open_actions) == 0, warn=len(open_actions) <= 2),
            "metric_summary": f"Open: {len(open_actions)} | In Progress: {len(in_progress_actions)} | Closed: {len(closed_actions)}",
            "details": {
                "total_actions": len(actions),
                "open_count": len(open_actions),
                "in_progress_count": len(in_progress_actions),
                "closed_count": len(closed_actions),
            },
            "action_required": "Review overdue corrective actions with PHC MOs before closing monthly minutes.",
        },
    ]

    summary_lines = [
        f"ALLURI SITHARAMA RAJU (ASR) DISTRICT — 12-POINT MONTHLY MALARIA REVIEW (SEC. 8F)",
        f"District: {district} | Review Period: {review_period}",
        "=" * 78,
    ]
    for item in agenda_items:
        summary_lines.append(
            f"{item['point_number']:02d}. {item['title']} [{item['status']}]\n"
            f"    Metrics: {item['metric_summary']}\n"
            f"    Action:  {item['action_required']}"
        )

    return {
        "district": district,
        "review_period": review_period,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mandate_reference": "ASR Malaria Elimination Framework — Section 8F (12-Point Monthly Review)",
        "total_points": len(agenda_items),
        "agenda_items": agenda_items,
        "printable_summary": "\n".join(summary_lines),
    }


@router.get("/corrective-actions", response_model=list[CorrectiveActionOut])
def list_corrective_actions(
    district: str | None = None,
    phc: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    q = db.query(CorrectiveAction)
    if district:
        q = q.filter(CorrectiveAction.district == district)
    if phc:
        q = q.filter(CorrectiveAction.phc == phc)
    if status:
        q = q.filter(CorrectiveAction.status == status)
    return q.order_by(CorrectiveAction.created_at.desc(), CorrectiveAction.id.desc()).all()


@router.post("/corrective-actions", response_model=CorrectiveActionOut, status_code=201)
def create_corrective_action(payload: CorrectiveActionCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    if not data.get("due_date"):
        data["due_date"] = date.today().isoformat()
    uid = f"CA-ASR-{date.today().year}-{uuid4().hex[:6].upper()}"
    rec = CorrectiveAction(action_uid=uid, **data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.patch("/corrective-actions/{action_id}", response_model=CorrectiveActionOut)
def update_corrective_action(
    action_id: int,
    payload: CorrectiveActionUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(CorrectiveAction).filter(CorrectiveAction.id == action_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Corrective action not found")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if val is not None:
            setattr(rec, field, val)
    rec.updated_at = utcnow()
    db.commit()
    db.refresh(rec)
    return rec
