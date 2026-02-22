from fastapi import APIRouter

from app.api import admin, auth, chat, documents, stream
from app.api.endpoints import chat_sessions

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(documents.router)
api_router.include_router(chat.router)
api_router.include_router(stream.router)
api_router.include_router(chat_sessions.router)
api_router.include_router(admin.router)
