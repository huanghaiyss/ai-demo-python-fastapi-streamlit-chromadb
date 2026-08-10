from typing import Any

from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    chunk_count: int


class UploadResponse(DocumentInfo):
    message: str


class QueryRequest(BaseModel):
    fault_description: str = Field(min_length=3, max_length=5000)
    top_k: int | None = Field(default=None, ge=1, le=20)


class RetrievedChunk(BaseModel):
    text: str
    source: str
    page: int | None = None
    chunk_index: int
    score: float


class QueryResponse(BaseModel):
    fault_description: str
    advice: str
    references: list[RetrievedChunk]
    llm_used: bool


class ReportRequest(BaseModel):
    equipment_name: str = "未指定设备"
    fault_description: str
    advice: str
    references: list[RetrievedChunk] = Field(default_factory=list)
    technician: str = ""


class ReportResponse(BaseModel):
    filename: str
    markdown: str


class HealthResponse(BaseModel):
    status: str
    collection_count: int
    embedding_model: str
    llm_configured: bool
    details: dict[str, Any] = {}
