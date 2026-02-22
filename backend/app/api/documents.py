from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.document import Document
from app.models.user import RoleEnum, User
from app.schemas.document import DocumentResponse
from app.services.rag_service import get_rag_service
from app.utils.file_utils import save_upload_file

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    file: UploadFile = File(...),
    use_advanced_parsing: bool = True,
    session_id: Optional[int] = None,  # NEW
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Document:
    path = save_upload_file(file)

    doc = Document(
        owner_id=current_user.id,
        filename=file.filename or "unnamed",
        content_type=file.content_type,
        storage_path=path,
        status="processing",
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        rag_service = get_rag_service()
        
        is_admin = current_user.role == RoleEnum.admin
        
        # Use advanced pipeline for PDFs if enabled
        if use_advanced_parsing and (file.filename or "").lower().endswith('.pdf'):
            print(f"🚀 Using advanced PDF processing for {file.filename}")
            chunk_count = rag_service.ingest_document_advanced(doc, is_admin=is_admin, session_id=session_id)
        elif (file.content_type or "").startswith("image/"):
            print(f"🖼️ Using OCR + Vision for standalone image: {file.filename}")
            chunk_count = rag_service.ingest_image(doc, is_admin=is_admin, session_id=session_id)
        else:
            print(f"📄 Using simple text extraction for {file.filename}")
            chunk_count = rag_service.ingest_document(doc, is_admin=is_admin, session_id=session_id)
        
        doc.chunk_count = chunk_count
        doc.status = "ready"
    except Exception as exc:
        doc.status = "failed"
        db.add(doc)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Belge islenemedi: {str(exc)}",
        ) from exc

    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.get("", response_model=list[DocumentResponse])
def list_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> list[Document]:
    query = db.query(Document)
    if current_user.role != RoleEnum.admin:
        query = query.filter(Document.owner_id == current_user.id)
    return query.order_by(Document.created_at.desc()).all()
