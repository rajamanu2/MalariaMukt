import csv
import io
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import IntegrationLog, MalariaCase, StockItem

router = APIRouter(prefix="/api/ihip", tags=["IHIP M1-M4 Surveillance"])


@router.get("/summary")
def ihip_summary(district: str | None = None, db: Session = Depends(get_db)):
    cq = db.query(MalariaCase)
    sq = db.query(StockItem)
    if district:
        cq = cq.filter(MalariaCase.district == district)
        sq = sq.filter(StockItem.district == district)
    cases = cq.all()
    stock = sq.all()
    total_tested = len(cases)
    positives = [c for c in cases if c.species != "Negative"]
    pf_count = sum(1 for c in positives if c.species == "P. falciparum")
    pv_count = sum(1 for c in positives if c.species == "P. vivax")
    imported_count = sum(1 for c in positives if c.case_classification == "Imported")
    tpr = round((len(positives) / total_tested * 100.0), 2) if total_tested else 0.0

    pq_eligible = [c for c in positives if c.pq_total_days > 0]
    avg_pq_adherence = (
        round(
            sum((c.pq_days_completed / c.pq_total_days) * 100.0 for c in pq_eligible)
            / len(pq_eligible),
            1,
        )
        if pq_eligible
        else 100.0
    )

    return {
        "m1_fever_cases_total": total_tested,
        "m2_microscopy_slides": sum(1 for c in cases if c.test_type == "Microscopy"),
        "m3_stock_items": len(stock),
        "m3_low_stock_alerts": sum(1 for s in stock if s.quantity_available < s.reorder_threshold),
        "m4_consolidated": {
            "total_suspects_tested": total_tested,
            "total_positive": len(positives),
            "pf_cases": pf_count,
            "pv_cases": pv_count,
            "indigenous_cases": len(positives) - imported_count,
            "imported_cases": imported_count,
            "test_positivity_rate_pct": tpr,
            "avg_14d_pq_adherence_pct": avg_pq_adherence,
            "treatment_failures_72h": sum(1 for c in positives if c.treatment_failure_72h),
        },
    }


@router.get("/export/m4.csv")
def export_m4_csv(db: Session = Depends(get_db)):
    cases = db.query(MalariaCase).order_by(MalariaCase.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "CaseUID",
            "ABHA_ID",
            "State",
            "District",
            "Block",
            "Village",
            "TestType",
            "Species",
            "Classification",
            "Regimen",
            "PQ_Blocked",
            "IHIP_Form",
            "IHIP_Sync",
        ]
    )
    for c in cases:
        writer.writerow(
            [
                c.case_uid,
                c.abha_id,
                c.state,
                c.district,
                c.block,
                c.village,
                c.test_type,
                c.species,
                c.case_classification,
                c.regimen_name,
                c.primaquine_blocked,
                c.ihip_form_type,
                c.ihip_sync_status,
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ncvbdc_ihip_m4_report.csv"},
    )


@router.get("/integration-logs")
def list_integration_logs(db: Session = Depends(get_db)):
    logs = (
        db.query(IntegrationLog)
        .order_by(IntegrationLog.created_at.desc(), IntegrationLog.id.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": log.id,
            "case_id": log.case_id,
            "case_uid": log.case_uid,
            "target_system": log.target_system,
            "ack_id": log.ack_id,
            "status": log.status,
            "payload_summary": log.payload_summary,
            "created_at": log.created_at,
        }
        for log in logs
    ]
