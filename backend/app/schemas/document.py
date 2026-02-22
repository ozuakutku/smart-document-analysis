from datetime import datetime

from pydantic import BaseModel


class DocumentResponse(BaseModel):
    id: int
    owner_id: int
    filename: str
    content_type: str | None
    status: str
    chunk_count: int
    created_at: datetime

    class Config:
        from_attributes = True
