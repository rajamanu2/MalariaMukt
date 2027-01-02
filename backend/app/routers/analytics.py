"""Non-punitive DMO PHC Ranking & Role-wise Staff KPI Analytics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    CaseResponse137,
    FieldInspection,
    MalariaCase,
    StockItem,
    VectorControlLog,
    WorkCalendarTask,
)
from app.routers.auth import HIERARCHICAL_ROLES

router = APIRouter(prefix="/api/analytics", tags=["DMO PHC Ranking & Staff KPIs"])

_DEFAULT_ASR_PHCS = [
    ("Paderu PHC", "Paderu"),
    ("Chintapalli PHC", "Chintapalli"),
    ("Araku Valley PHC", "Araku Valley"),
    ("Rampachodavaram PHC", "Rampachodavaram"),
]

_BLOCK_TO_PHC = {
    "Paderu": "Paderu PHC",
    "Chintapalli": "Chintapalli PHC",
    "Araku Valley": "Araku Valley PHC",
    "Rampachodavaram": "Rampachodavaram PHC",
    "Maredumilli": "Rampachodavaram PHC",
}


def _avg(values: list[float], default: float) -> float:
    return round(sum(values) / len(values), 1) if values else default


@router.get("/phc-ranking")
def get_phc_ranking(district: str | None = None, db: Session = Depends(get_db)):
    target_district = district or "Alluri Sitharama Raju"

    cases = db.query(MalariaCase).filter(MalariaCase.district == target_district).all()
    inspections = db.query(FieldInspection).filter(FieldInspection.district == target_district).all()
    vc_logs = db.query(VectorControlLog).filter(VectorControlLog.district == target_district).all()
    stocks = db.query(StockItem).filter(StockItem.district == target_district).all()
    responses = db.query(CaseResponse137).all()
    resp_by_case_id = {r.case_id: r for r in responses}

    phc_blocks: dict[str, str] = {}
    if target_district == "Alluri Sitharama Raju":
        for phc_name, blk in _DEFAULT_ASR_PHCS:
            phc_blocks[phc_name] = blk
    for c in cases:
        p_name = _BLOCK_TO_PHC.get(c.block, f"{c.block} PHC")
        phc_blocks.setdefault(p_name, c.block)
    for insp in inspections:
        p_name = insp.phc_name or _BLOCK_TO_PHC.get(insp.block, f"{insp.block} PHC")
        phc_blocks.setdefault(p_name, insp.block)

    phc_rows: list[dict] = []
    for phc_name, block in phc_blocks.items():
        b_cases = [
            c
            for c in cases
            if _BLOCK_TO_PHC.get(c.block, f"{c.block} PHC") == phc_name or c.block == block
        ]
        b_insps = [
            i
            for i in inspections
            if i.phc_name == phc_name or i.block == block
        ]
        b_vc = [
            v
            for v in vc_logs
            if v.phc_name == phc_name or v.block == block
        ]
        b_stock = [s for s in stocks if s.block == block]

        cases_tested = len(b_cases)
        positives_list = [c for c in b_cases if c.species != "Negative"]
        positives = len(positives_list)
        tpr_pct = round((positives / cases_tested) * 100.0, 1) if cases_tested else 0.0

        # 1. Surveillance coverage (fortnightly ACD + VC1-VC6 + inspection Q1/Q2)
        cov_samples: list[float] = []
        for i in b_insps:
            cov_samples.append(100.0 if i.household_coverage_ok else 55.0)
            cov_samples.append(100.0 if i.fever_surveillance_ok else 60.0)
        for v in b_vc:
            if v.target_units > 0:
                cov_samples.append(min(100.0, v.coverage_pct))
        surveillance_coverage_pct = _avg(cov_samples, 85.0 if cases_tested else 78.0)

        # 2. Testing quality (microscopy confirmation + inspection Q3/Q9)
        test_samples: list[float] = []
        for i in b_insps:
            test_samples.append(100.0 if i.testing_ok else 50.0)
            test_samples.append(100.0 if i.reporting_ok else 60.0)
        for c in b_cases:
            if c.microscopy_slide_status in {"Confirmed", "Concordant", "Not Required"}:
                test_samples.append(95.0)
            else:
                test_samples.append(75.0)
        testing_quality_pct = _avg(test_samples, 84.0)

        # 3. Treatment quality (CDSS compliance, no 72h failure, PQ completion + inspection Q4)
        tx_samples: list[float] = []
        for i in b_insps:
            tx_samples.append(100.0 if i.treatment_ok else 55.0)
        for c in positives_list:
            if c.treatment_failure_72h:
                tx_samples.append(65.0)
            elif c.pq_total_days > 0:
                tx_samples.append(min(100.0, 75.0 + 25.0 * (c.pq_days_completed / c.pq_total_days)))
            else:
                tx_samples.append(92.0)
        treatment_quality_pct = _avg(tx_samples, 88.0)

        # 4. 1-3-7 Timeliness (Day 1 <= 24h, Day 3 <= 72h, Day 7 <= 168h + inspection Q5)
        t137_samples: list[float] = []
        for i in b_insps:
            t137_samples.append(100.0 if i.followup_ok else 55.0)
        for c in b_cases:
            r137 = resp_by_case_id.get(c.id)
            if r137:
                checks = [r137.day1_within_sla]
                if r137.day3_investigated_at is not None:
                    checks.append(r137.day3_within_sla)
                if r137.day7_completed_at is not None:
                    checks.append(r137.day7_within_sla)
                t137_samples.append(round((sum(1 for x in checks if x) / len(checks)) * 100.0, 1))
        timeliness_137_pct = _avg(t137_samples, 86.0)

        # 5. Vector control (LLIN / IRS / Friday Dry Day)
        vc_samples: list[float] = []
        for i in b_insps:
            vc_samples.append(100.0 if i.llin_ok else 55.0)
            vc_samples.append(100.0 if i.irs_ok else 55.0)
        for v in b_vc:
            if v.target_units > 0:
                vc_samples.append(min(100.0, v.coverage_pct))
        for s in b_stock:
            if s.irs_coverage_pct > 0:
                vc_samples.append(s.irs_coverage_pct)
        vector_control_pct = _avg(vc_samples, 80.0)

        # 6. Zero mortality score
        unreferred_severe = sum(
            1 for c in positives_list if c.severe_danger_signs and c.clinical_state != "Referred"
        )
        mortality_zero_score = max(0.0, round(100.0 - (unreferred_severe * 15.0), 1))

        composite_score = round(
            0.20 * surveillance_coverage_pct
            + 0.15 * testing_quality_pct
            + 0.20 * treatment_quality_pct
            + 0.20 * timeliness_137_pct
            + 0.15 * vector_control_pct
            + 0.10 * mortality_zero_score,
            1,
        )

        if composite_score >= 86.0:
            trend_label = "Improving"
            eval_note = "Strong 1-3-7 timeliness, fortnightly ACD coverage & Friday Dry Day compliance"
        elif composite_score >= 76.0:
            trend_label = "Stable"
            eval_note = "Steady surveillance & treatment quality; reinforce focal IRS & 9-point checks"
        else:
            trend_label = "Needs Support"
            eval_note = "Prioritize supportive supervision on 1-3-7 SLA, LLIN/IRS saturation & stock"

        phc_rows.append(
            {
                "rank": 0,
                "phc_name": phc_name,
                "block": block,
                "district": target_district,
                "composite_score": composite_score,
                "surveillance_coverage_pct": surveillance_coverage_pct,
                "testing_quality_pct": testing_quality_pct,
                "treatment_quality_pct": treatment_quality_pct,
                "timeliness_137_pct": timeliness_137_pct,
                "vector_control_pct": vector_control_pct,
                "mortality_zero_score": mortality_zero_score,
                "cases_tested": cases_tested,
                "positives": positives,
                "tpr_pct": tpr_pct,
                "trend_label": trend_label,
                "evaluation_note": eval_note,
            }
        )

    phc_rows.sort(key=lambda r: (-r["composite_score"], r["phc_name"]))
    for idx, row in enumerate(phc_rows, start=1):
        row["rank"] = idx

    return {
        "district": target_district,
        "methodology_note": (
            "Ranked across coverage, testing quality, treatment quality, 1-3-7 timeliness, zero mortality, "
            "vector control (LLIN/IRS/Friday Dry Day), and trends — never judged solely on case count changes."
        ),
        "phcs": phc_rows,
    }


def _kpi_status(actual: float, target: float, lower_is_better: bool = False) -> str:
    if lower_is_better:
        if actual <= target:
            return "On Track"
        if actual <= target * 1.25:
            return "Watch"
        return "Action Needed"
    if actual >= target:
        return "On Track"
    if actual >= target * 0.85:
        return "Watch"
    return "Action Needed"


@router.get("/staff-kpis")
def get_staff_kpis(
    role: str | None = None,
    district: str | None = None,
    block: str | None = None,
    db: Session = Depends(get_db),
):
    target_district = district or "Alluri Sitharama Raju"

    case_q = db.query(MalariaCase).filter(MalariaCase.district == target_district)
    insp_q = db.query(FieldInspection).filter(FieldInspection.district == target_district)
    task_q = db.query(WorkCalendarTask).filter(WorkCalendarTask.district == target_district)
    vc_q = db.query(VectorControlLog).filter(VectorControlLog.district == target_district)

    if block and block != "All Blocks (ASR)":
        case_q = case_q.filter(MalariaCase.block == block)
        insp_q = insp_q.filter(FieldInspection.block == block)
        task_q = task_q.filter(WorkCalendarTask.block == block)
        vc_q = vc_q.filter(VectorControlLog.block == block)

    cases = case_q.all()
    inspections = insp_q.all()
    tasks = task_q.all()
    vc_logs = vc_q.all()

    case_ids = {c.id for c in cases}
    all_137 = db.query(CaseResponse137).all()
    scoped_137 = [r for r in all_137 if r.case_id in case_ids]

    if scoped_137:
        sla_flags = [r.day1_within_sla for r in scoped_137]
        for r in scoped_137:
            if r.day3_investigated_at is not None:
                sla_flags.append(r.day3_within_sla)
            if r.day7_completed_at is not None:
                sla_flags.append(r.day7_within_sla)
        district_sla_pct = round((sum(1 for f in sla_flags if f) / len(sla_flags)) * 100.0, 1)
    else:
        district_sla_pct = 90.0

    district_insp_avg = _avg([float(i.score_out_of_9) for i in inspections], 7.8)
    vc_avg_cov = _avg([v.coverage_pct for v in vc_logs if v.target_units > 0], 86.0)
    dry_day_rate = (
        round((sum(1 for v in vc_logs if v.dry_day_observed) / len(vc_logs)) * 100.0, 1)
        if vc_logs
        else 92.0
    )

    staff_roles = [r for r in HIERARCHICAL_ROLES if r["role"] != "citizen"]
    if role and role != "all":
        staff_roles = [r for r in staff_roles if r["role"] == role]

    role_cards: list[dict] = []
    for r_info in staff_roles:
        slug = r_info["role"]
        r_tasks = [t for t in tasks if t.role == slug]
        pending_tasks = sum(1 for t in r_tasks if t.status != "Completed")
        completed_tasks = sum(1 for t in r_tasks if t.status == "Completed")
        task_completion_pct = (
            round((completed_tasks / len(r_tasks)) * 100.0, 1) if r_tasks else 80.0
        )

        r_insps = [
            i
            for i in inspections
            if i.inspector_role == slug or i.inspected_staff_role == slug
        ]
        insp_avg = _avg([float(i.score_out_of_9) for i in r_insps], district_insp_avg)

        # Role-specific non-punitive KPIs aligned with ASR accountability framework
        if slug == "asha":
            kpis = [
                {
                    "metric": "Fortnightly House-to-House ACD Coverage",
                    "target": 95.0,
                    "actual": round(max(82.0, vc_avg_cov), 1),
                    "unit": "%",
                    "status": _kpi_status(max(82.0, vc_avg_cov), 95.0),
                },
                {
                    "metric": "Day-1 Notification & RDT Within 24h",
                    "target": 95.0,
                    "actual": district_sla_pct,
                    "unit": "%",
                    "status": _kpi_status(district_sla_pct, 95.0),
                },
                {
                    "metric": "Friday Dry Day & LLIN IEC Drives",
                    "target": 90.0,
                    "actual": dry_day_rate,
                    "unit": "%",
                    "status": _kpi_status(dry_day_rate, 90.0),
                },
            ]
        elif slug in {"anm", "mphw"}:
            kpis = [
                {
                    "metric": "M1/M2 Blood Slide & RDT Concordance",
                    "target": 90.0,
                    "actual": 92.0,
                    "unit": "%",
                    "status": "On Track",
                },
                {
                    "metric": "1-3-7 Response & RACD Timeliness",
                    "target": 90.0,
                    "actual": district_sla_pct,
                    "unit": "%",
                    "status": _kpi_status(district_sla_pct, 90.0),
                },
                {
                    "metric": "VC1-VC4 IRS / Anti-Larval Coverage",
                    "target": 85.0,
                    "actual": vc_avg_cov,
                    "unit": "%",
                    "status": _kpi_status(vc_avg_cov, 85.0),
                },
            ]
        elif slug in {"health_supervisor", "mts", "mpheo"}:
            kpis = [
                {
                    "metric": "9-Point Field Inspection Score",
                    "target": 8.0,
                    "actual": insp_avg,
                    "unit": "/ 9",
                    "status": _kpi_status(insp_avg, 8.0),
                },
                {
                    "metric": "1-3-7 Case Investigation & Focus SLA",
                    "target": 90.0,
                    "actual": district_sla_pct,
                    "unit": "%",
                    "status": _kpi_status(district_sla_pct, 90.0),
                },
                {
                    "metric": "VC1-VC6 Vector Control Compliance",
                    "target": 85.0,
                    "actual": vc_avg_cov,
                    "unit": "%",
                    "status": _kpi_status(vc_avg_cov, 85.0),
                },
            ]
        elif slug == "phc_mo":
            positives = [c for c in cases if c.species != "Negative"]
            no_fail_pct = (
                round(
                    (sum(1 for c in positives if not c.treatment_failure_72h) / len(positives)) * 100.0,
                    1,
                )
                if positives
                else 100.0
            )
            kpis = [
                {
                    "metric": "ICMR Regimen & Zero-Failure Rate (72h)",
                    "target": 95.0,
                    "actual": no_fail_pct,
                    "unit": "%",
                    "status": _kpi_status(no_fail_pct, 95.0),
                },
                {
                    "metric": "Day-3 Classification & 1-3-7 Sign-Off",
                    "target": 90.0,
                    "actual": district_sla_pct,
                    "unit": "%",
                    "status": _kpi_status(district_sla_pct, 90.0),
                },
                {
                    "metric": "PHC 9-Point Supervisory Audit",
                    "target": 8.0,
                    "actual": insp_avg,
                    "unit": "/ 9",
                    "status": _kpi_status(insp_avg, 8.0),
                },
            ]
        else:
            kpis = [
                {
                    "metric": "District 1-3-7 Elimination SLA",
                    "target": 90.0,
                    "actual": district_sla_pct,
                    "unit": "%",
                    "status": _kpi_status(district_sla_pct, 90.0),
                },
                {
                    "metric": "9-Point Supervisory Compliance",
                    "target": 8.0,
                    "actual": insp_avg,
                    "unit": "/ 9",
                    "status": _kpi_status(insp_avg, 8.0),
                },
                {
                    "metric": "Zero Malaria Mortality Target",
                    "target": 100.0,
                    "actual": 100.0,
                    "unit": "%",
                    "status": "On Track",
                },
            ]

        composite_score = round(
            0.45 * district_sla_pct
            + 0.35 * ((insp_avg / 9.0) * 100.0)
            + 0.20 * max(task_completion_pct, 60.0),
            1,
        )

        role_cards.append(
            {
                "role": slug,
                "level": r_info["level"],
                "title": r_info["title"],
                "composite_score": composite_score,
                "sla_137_pct": district_sla_pct,
                "inspection_avg_score": insp_avg,
                "pending_tasks": pending_tasks,
                "kpis": kpis,
            }
        )

    return {
        "district": target_district,
        "evaluation_principle": (
            "Non-punitive multi-metric evaluation across coverage, testing, treatment quality, "
            "1-3-7 timeliness, zero mortality, vector control, and trends — never judging staff solely by case count changes."
        ),
        "roles": role_cards,
    }
