"""RAG Chatbot API endpoints backed by context/ and knowledge_base/ folders."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag_engine import answer_query, list_knowledge_sources

router = APIRouter(prefix="/api/chat", tags=["rag-chatbot"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=8)
    abha_id: str | None = None
    patient_name: str | None = None


@router.get("/sources")
def get_chat_sources() -> dict:
    """List all indexed files in context/ and knowledge_base/."""
    return list_knowledge_sources()


@router.post("")
def post_chat(req: ChatRequest, db: Session = Depends(get_db)) -> dict:
    """Answer user questions using RAG over context/ + knowledge_base/ + patient folder + live DB stats."""
    return answer_query(
        req.message,
        db=db,
        top_k=req.top_k,
        abha_id=req.abha_id,
        patient_name=req.patient_name,
    )
