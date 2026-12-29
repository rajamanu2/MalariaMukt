from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import StockItem
from app.schemas import StockUpdateRequest

router = APIRouter(prefix="/api/inventory", tags=["Stock & Vector Control"])


@router.get("")
def list_stock(district: str | None = None, db: Session = Depends(get_db)):
    q = db.query(StockItem)
    if district:
        q = q.filter(StockItem.district == district)
    items = q.order_by(StockItem.district, StockItem.block).all()
    return [
        {
            "id": s.id,
            "block": s.block,
            "district": s.district,
            "commodity": s.commodity,
            "category": s.category,
            "quantity_available": s.quantity_available,
            "reorder_threshold": s.reorder_threshold,
            "unit": s.unit,
            "irs_coverage_pct": s.irs_coverage_pct,
            "low_stock": s.quantity_available < s.reorder_threshold,
        }
        for s in items
    ]


@router.patch("/{item_id}")
def update_stock(item_id: int, payload: StockUpdateRequest, db: Session = Depends(get_db)):
    item = db.query(StockItem).filter(StockItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Stock item not found")
    item.quantity_available = payload.quantity_available
    if payload.irs_coverage_pct is not None:
        item.irs_coverage_pct = payload.irs_coverage_pct
    db.commit()
    db.refresh(item)
    return item
