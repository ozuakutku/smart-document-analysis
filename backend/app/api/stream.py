import json

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from datetime import datetime
from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.chat import ChatMessage, ChatSession
from app.models.document import Document
from app.models.user import User
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/chat", tags=["chat-stream"])


class StreamChatRequest(BaseModel):
    question: str
    document_ids: list[int] | None = None
    session_id: int | None = None  # Sohbet geçmişi için


@router.post("/stream")
async def stream_chat(
    payload: StreamChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Streaming chat endpoint - SSE (Server-Sent Events)
    Token-by-token yanıt döner + Conversation history
    """
    # Belgeler herkese açık
    doc_query = db.query(Document)

    if payload.document_ids:
        doc_query = doc_query.filter(Document.id.in_(payload.document_ids))

    docs = doc_query.all()
    usable_ids = [d.id for d in docs] if docs else None

    # Chat history al (eğer session_id varsa)
    chat_history = []
    if payload.session_id:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.session_id == payload.session_id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        # Son 10 mesajı al (çok uzun olmasın)
        recent_messages = messages[-10:] if len(messages) > 10 else messages
        chat_history = [
            {"role": msg.role, "content": msg.content}
            for msg in recent_messages
        ]

    # ✅ KULLANICI MESAJINI KAYDET
    if payload.session_id:
        user_msg = ChatMessage(
            session_id=payload.session_id,
            role="user",
            content=payload.question,
            sources=None
        )
        db.add(user_msg)
        
        # Session başlığını güncelle (eğer varsayılan başlık ise)
        session = db.query(ChatSession).get(payload.session_id)
        if session and (session.title == "Yeni Sohbet" or not session.title):
            session.title = payload.question[:50] + ("..." if len(payload.question) > 50 else "")
        
        session.updated_at = datetime.utcnow()
        db.commit()

    # Capture user_id before generator to avoid detached session error
    user_id = current_user.id

    def generate():
        """SSE generator"""
        full_assistant_content = ""
        sources = []
        try:
            for event in get_rag_service().answer_question_stream(
                owner_id=user_id,
                question=payload.question,
                document_ids=usable_ids,
                chat_history=chat_history,
                session_id=payload.session_id,  # ✅ SESSION BAZLI FİLTRELEME
            ):
                if event["type"] == "token":
                    full_assistant_content += event["data"]
                elif event["type"] == "sources":
                    sources = event["data"]
                elif event["type"] == "error":
                    full_assistant_content = f"Hata: {event['data']}"
                
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
            
            # ✅ ASİSTAN MESAJINI KAYDET (Hatalar dahil)
            if payload.session_id and full_assistant_content:
                # Yeni bir DB session açalım çünkü generator uzun sürebilir ve main session kapanabilir
                from app.db.session import SessionLocal
                with SessionLocal() as db_session:
                    assistant_msg = ChatMessage(
                        session_id=payload.session_id,
                        role="assistant",
                        content=full_assistant_content,
                        sources=json.dumps(sources)
                    )
                    db_session.add(assistant_msg)
                    db_session.commit()
                    
        except Exception as e:
            # Beklenmedik bir Python hatası durumunda mesajı kaydet ve event gönder
            err_msg = f"Sistem Hatası: {str(e)}"
            error_event = {"type": "error", "data": err_msg}
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
            
            if payload.session_id:
                from app.db.session import SessionLocal
                with SessionLocal() as db_session:
                    assistant_msg = ChatMessage(
                        session_id=payload.session_id,
                        role="assistant",
                        content=err_msg,
                        sources="[]"
                    )
                    db_session.add(assistant_msg)
                    db_session.commit()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Nginx buffering'i kapat
        },
    )
