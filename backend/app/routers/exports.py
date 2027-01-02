"""Official Statutory CSV Export Endpoints for NCVBDC / ASR District Governance."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FieldInspection, VectorControlLog
from app.routers.analytics import get_phc_ranking
from app.routers.compliance_audit import get_client_ip, record_audit
from app.routers.governance import get_monthly_review

router = APIRouter(prefix="/api/exports", tags=["Official Statutory CSV Exports"])


def _build_csv_response(headers: list[str], rows: list[list[object]], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(headers)
    for row in rows:
        writer.writerow(["" if v is None else v for v in row])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/vc-formats.csv")
def export_vc_formats_csv(
    request: Request,
    format_code: str | None = None,
    district: str | None = None,
    block: str | None = None,
    db: Session = Depends(get_db),
):
    """Export all NCVBDC VC1-VC6 Vector Control & Friday Dry Day records as CSV."""
    q = db.query(VectorControlLog)
    if format_code:
        q = q.filter(VectorControlLog.format_code == format_code)
    if district:
        q = q.filter(VectorControlLog.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(VectorControlLog.block == block)
    records = q.order_by(VectorControlLog.created_at.desc(), VectorControlLog.id.desc()).all()

    headers = [
        "Record UID",
        "Format Code",
        "Format Title",
        "District",
        "Block",
        "PHC",
        "Village",
        "Reporting Period",
        "Target Units",
        "Covered Units",
        "Coverage %",
        "Friday Dry Day Observed",
        "Larvicide Used",
        "LLIN Distributed",
        "IRS Rooms Sprayed",
        "Submitted By",
        "Submitted Role",
        "Remarks",
        "Created At",
    ]
    rows = [
        [
            r.record_uid,
            r.format_code,
            r.format_title,
            r.district,
            r.block,
            r.phc_name,
            r.village,
            r.reporting_period,
            r.target_units,
            r.covered_units,
            r.coverage_pct,
            "Yes" if r.dry_day_observed else "No",
            r.larvicide_used,
            r.llin_distributed,
            r.irs_rooms_sprayed,
            r.submitted_by,
            r.submitted_role,
            r.remarks,
            r.created_at.isoformat() if r.created_at else "",
        ]
        for r in records
    ]

    record_audit(
        db,
        actor_role="officer",
        actor_name="Statutory Export",
        action="EXPORT_CSV",
        resource="/api/exports/vc-formats.csv",
        details=f"Rows={len(rows)} | Format={format_code or 'ALL'} | District={district or 'ALL'}",
        ip_address=get_client_ip(request),
    )
    return _build_csv_response(headers, rows, "asr_vc1_vc6_vector_control.csv")


@router.get("/phc-scorecard.csv")
def export_phc_scorecard_csv(
    request: Request,
    district: str | None = None,
    db: Session = Depends(get_db),
):
    """Export non-punitive PHC Ranking & KPI Scorecard as CSV."""
    ranking = get_phc_ranking(district=district, db=db)
    phcs = ranking.get("phcs", [])

    headers = [
        "Rank",
        "PHC Name",
        "Block",
        "District",
        "Composite Score",
        "Surveillance Coverage %",
        "Testing Quality %",
        "Treatment Quality %",
        "1-3-7 Timeliness %",
        "Vector Control %",
        "Zero Mortality Score",
        "Cases Tested",
        "Positives",
        "TPR %",
        "Trend Label",
        "Evaluation Note",
    ]
    rows = [
        [
            p["rank"],
            p["phc_name"],
            p["block"],
            p["district"],
            p["composite_score"],
            p["surveillance_coverage_pct"],
            p["testing_quality_pct"],
            p["treatment_quality_pct"],
            p["timeliness_137_pct"],
            p["vector_control_pct"],
            p["mortality_zero_score"],
            p["cases_tested"],
            p["positives"],
            p["tpr_pct"],
            p["trend_label"],
            p["evaluation_note"],
        ]
        for p in phcs
    ]

    record_audit(
        db,
        actor_role="officer",
        actor_name="Statutory Export",
        action="EXPORT_CSV",
        resource="/api/exports/phc-scorecard.csv",
        details=f"Rows={len(rows)} | District={ranking.get('district', 'Alluri Sitharama Raju')}",
        ip_address=get_client_ip(request),
    )
    return _build_csv_response(headers, rows, "asr_phc_ranking_scorecard.csv")


@router.get("/monthly-review.csv")
def export_monthly_review_csv(
    request: Request,
    district: str = "Alluri Sitharama Raju",
    db: Session = Depends(get_db),
):
    """Export the 12-Point Monthly District Review Agenda (Sec. 8F) as CSV."""
    review = get_monthly_review(district=district, db=db)
    items = review.get("agenda_items", [])

    headers = [
        "Point Number",
        "Agenda Title",
        "Status",
        "Metric Summary",
        "Action Required",
        "District",
        "Review Period",
    ]
    rows = [
        [
            item["point_number"],
            item["title"],
            item["status"],
            item["metric_summary"],
            item["action_required"],
            review.get("district", district),
            review.get("review_period", ""),
        ]
        for item in items
    ]

    record_audit(
        db,
        actor_role="officer",
        actor_name="Statutory Export",
        action="EXPORT_CSV",
        resource="/api/exports/monthly-review.csv",
        details=f"Points={len(rows)} | District={review.get('district', district)} | Period={review.get('review_period', '')}",
        ip_address=get_client_ip(request),
    )
    return _build_csv_response(headers, rows, "asr_12point_monthly_review.csv")


@router.get("/inspections.csv")
def export_inspections_csv(
    request: Request,
    district: str | None = None,
    block: str | None = None,
    status: str | None = None,
    db: Session = Depends(get_db),
):
    """Export all 9-Point Supervisory Field Inspection records as CSV."""
    q = db.query(FieldInspection)
    if district:
        q = q.filter(FieldInspection.district == district)
    if block and block != "All Blocks (ASR)":
        q = q.filter(FieldInspection.block == block)
    if status:
        q = q.filter(FieldInspection.status == status)
    records = q.order_by(FieldInspection.inspection_date.desc(), FieldInspection.id.desc()).all()

    headers = [
        "Inspection UID",
        "Inspection Date",
        "District",
        "Block",
        "PHC",
        "Sub-Center",
        "Village",
        "Inspector Name",
        "Inspector Role",
        "Inspected Staff",
        "Staff Role",
        "Score (/9)",
        "Compliance %",
        "Status",
        "Q1 Household Coverage",
        "Q2 Fever Surveillance",
        "Q3 Testing",
        "Q4 Treatment",
        "Q5 Follow-up",
        "Q6 LLIN",
        "Q7 IRS",
        "Q8 Registers",
        "Q9 Reporting",
        "Observations",
        "Corrective Action",
    ]
    rows = [
        [
            r.inspection_uid,
            r.inspection_date,
            r.district,
            r.block,
            r.phc_name,
            r.sub_center,
            r.village,
            r.inspector_name,
            r.inspector_role,
            r.inspected_staff_name,
            r.inspected_staff_role,
            r.score_out_of_9,
            r.compliance_pct,
            r.status,
            "Pass" if r.household_coverage_ok else "Fail",
            "Pass" if r.fever_surveillance_ok else "Fail",
            "Pass" if r.testing_ok else "Fail",
            "Pass" if r.treatment_ok else "Fail",
            "Pass" if r.followup_ok else "Fail",
            "Pass" if r.llin_ok else "Fail",
            "Pass" if r.irs_ok else "Fail",
            "Pass" if r.registers_ok else "Fail",
            "Pass" if r.reporting_ok else "Fail",
            r.observations,
            r.corrective_action,
        ]
        for r in records
    ]

    record_audit(
        db,
        actor_role="officer",
        actor_name="Statutory Export",
        action="EXPORT_CSV",
        resource="/api/exports/inspections.csv",
        details=f"Rows={len(rows)} | District={district or 'ALL'} | Block={block or 'ALL'}",
        ip_address=get_client_ip(request),
    )
    return _build_csv_response(headers, rows, "asr_9point_field_inspections.csv")
