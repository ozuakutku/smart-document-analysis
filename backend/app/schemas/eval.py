from pydantic import BaseModel, Field


class EvalSample(BaseModel):
    question: str = Field(min_length=2)
    ground_truth: str = Field(min_length=2)
    document_ids: list[int] | None = None


class EvalRequest(BaseModel):
    samples: list[EvalSample]


class EvalResponse(BaseModel):
    metrics: dict[str, float]
