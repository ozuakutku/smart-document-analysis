from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    document_ids: list[int] | None = None


class ChatResponse(BaseModel):
    answer: str
    sources: list[str]
