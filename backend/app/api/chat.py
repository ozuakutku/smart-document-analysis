from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.document import Document
from app.models.user import RoleEnum, User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/ask", response_model=ChatResponse)
def ask_question(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChatResponse:
    # Belgeler artık herkese açık - owner_id kontrolü kaldırıldı
    doc_query = db.query(Document)

    if payload.document_ids:
        doc_query = doc_query.filter(Document.id.in_(payload.document_ids))

    docs = doc_query.all()
    if not docs:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Soru sorabilmek icin once en az bir belge yukleyin",
        )

    usable_ids = [d.id for d in docs]
    try:
        # owner_id artık önemsiz - herkes tüm belgelere erişebilir
        answer, sources = get_rag_service().answer_question(
            owner_id=None,  # Artık kullanılmıyor
            question=payload.question,
            document_ids=usable_ids,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Soru yanitlanamadi: {str(exc)}",
        ) from exc

    return ChatResponse(answer=answer, sources=sources)
