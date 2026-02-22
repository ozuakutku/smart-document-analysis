import json
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.user import User
from app.services.rag_service import RagService

router = APIRouter(prefix="/chat", tags=["chat"])


# Pydantic models
class ChatSessionCreate(BaseModel):
    title: str = "Yeni Sohbet"


class ChatSessionResponse(BaseModel):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    last_message: str | None

    class Config:
        from_attributes = True


class ChatMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    sources: list[str]
    created_at: datetime

    class Config:
        from_attributes = True


class SendMessageRequest(BaseModel):
    session_id: int
    message: str
    document_ids: list[int] | None = None


class SendMessageResponse(BaseModel):
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


@router.get("/sessions", response_model=list[ChatSessionResponse])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Kullanıcının tüm chat oturumlarını listele"""
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.owner_id == current_user.id)
        .order_by(ChatSession.updated_at.desc())
        .all()
    )

    result = []
    for session in sessions:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.desc())
            .all()
        )
        
        last_msg = messages[0].content if messages else None
        
        result.append(
            ChatSessionResponse(
                id=session.id,
                title=session.title,
                created_at=session.created_at,
                updated_at=session.updated_at,
                message_count=len(messages),
                last_message=last_msg[:50] + "..." if last_msg and len(last_msg) > 50 else last_msg,
            )
        )
    
    return result


@router.post("/sessions", response_model=ChatSessionResponse)
def create_session(
    payload: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Yeni chat oturumu oluştur"""
    session = ChatSession(
        owner_id=current_user.id,
        title=payload.title,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    return ChatSessionResponse(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        message_count=0,
        last_message=None,
    )


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageResponse])
def get_session_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Belirli bir oturumun tüm mesajlarını getir"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    
    result = []
    for msg in messages:
        sources = json.loads(msg.sources) if msg.sources else []
        result.append(
            ChatMessageResponse(
                id=msg.id,
                role=msg.role,
                content=msg.content,
                sources=sources,
                created_at=msg.created_at,
            )
        )
    
    return result


@router.post("/sessions/{session_id}/messages", response_model=SendMessageResponse)
def send_message(
    session_id: int,
    payload: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Oturuma yeni mesaj gönder ve cevap al"""
    # Session kontrolü
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    # Kullanıcı mesajını kaydet
    user_message = ChatMessage(
        session_id=session_id,
        role="user",
        content=payload.message,
        sources=None,
    )
    db.add(user_message)
    
    # RAG ile cevap al
    from app.services.rag_service import get_rag_service
    rag = get_rag_service()
    answer, sources = rag.answer_question(
        owner_id=current_user.id,
        question=payload.message,
        document_ids=payload.document_ids,
        session_id=session_id,  # ✅ SESSION BAZLI FİLTRELEME
    )
    
    # Assistant mesajını kaydet
    assistant_message = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=answer,
        sources=json.dumps(sources),
    )
    db.add(assistant_message)
    
    # Session güncelleme zamanını güncelle
    session.updated_at = datetime.utcnow()
    
    # İlk mesaj ise session title'ı güncelle
    if len(db.query(ChatMessage).filter(ChatMessage.session_id == session_id).all()) == 0:
        # İlk 50 karakteri title yap
        session.title = payload.message[:50] + ("..." if len(payload.message) > 50 else "")
    
    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)
    
    return SendMessageResponse(
        user_message=ChatMessageResponse(
            id=user_message.id,
            role=user_message.role,
            content=user_message.content,
            sources=[],
            created_at=user_message.created_at,
        ),
        assistant_message=ChatMessageResponse(
            id=assistant_message.id,
            role=assistant_message.role,
            content=assistant_message.content,
            sources=sources,
            created_at=assistant_message.created_at,
        ),
    )


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Chat oturumunu sil"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted"}


@router.patch("/sessions/{session_id}/title")
def update_session_title(
    session_id: int,
    payload: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Chat oturumu başlığını güncelle"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    session.title = payload.title
    session.updated_at = datetime.utcnow()
    db.commit()
    
    return {"message": "Title updated"}
