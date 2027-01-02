"""RAG Chatbot API endpoints backed by context/ and knowledge_base/ folders."""

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag_engine import answer_query, list_knowledge_sources, save_uploaded_knowledge
from app.routers.compliance_audit import record_audit

router = APIRouter(prefix="/api/chat", tags=["rag-chatbot"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=8)
    abha_id: str | None = None
    patient_name: str | None = None
    doc_id: int | None = None
    lang_code: str = "en"
    role: str = "citizen"
    current_screen: str = ""
    disease: str | None = None


@router.get("/sources")
def get_chat_sources() -> dict:
    """List all indexed files in context/ and knowledge_base/."""
    return list_knowledge_sources()


@router.post("/upload-knowledge", status_code=201)
async def upload_knowledge_document(
    request: Request,
    file: UploadFile = File(...),
    folder: str = Form("knowledge_base"),
    uploaded_by: str = Form("DMHO / Officer"),
    role: str = Form("dmho"),
    db: Session = Depends(get_db),
) -> dict:
    """Upload a government circular (.md, .txt, .csv, .pdf) directly into the RAG knowledge base."""
    filename = file.filename or "circular.txt"
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in {".md", ".txt", ".csv", ".pdf"}:
        raise HTTPException(status_code=400, detail="Supported formats: .md, .txt, .csv, .pdf")

    raw = await file.read()
    if len(raw) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="File exceeds 5 MB limit.")
    try:
        result = save_uploaded_knowledge(raw, filename, folder=folder)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    record_audit(
        db,
        actor_role=role,
        actor_name=uploaded_by,
        action="RAG_KB_UPLOAD",
        resource=f"{result['folder']}/{result['file']}",
        details=f"Indexed {result['chunks_added']} chunk(s) into RAG",
        ip_address=request.client.host if request.client else "127.0.0.1",
    )
    return result


@router.post("")
def post_chat(req: ChatRequest, db: Session = Depends(get_db)) -> dict:
    """Answer user questions using LangGraph + hybrid RAG over context/ + knowledge_base/ + patient folder + live DB stats."""
    return answer_query(
        req.message,
        db=db,
        top_k=req.top_k,
        abha_id=req.abha_id,
        patient_name=req.patient_name,
        doc_id=req.doc_id,
        lang_code=req.lang_code,
        role=req.role,
        current_screen=req.current_screen,
        disease=req.disease,
    )
