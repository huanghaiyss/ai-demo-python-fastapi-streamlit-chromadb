from functools import lru_cache

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.config import get_settings
from app.models import (
    DocumentInfo,
    HealthResponse,
    QueryRequest,
    QueryResponse,
    ReportRequest,
    ReportResponse,
    UploadResponse,
)
from app.services.documents import parse_document
from app.services.knowledge_base import KnowledgeBase
from app.services.llm import LLMService
from app.services.reports import build_report

router = APIRouter(prefix="/api")


@lru_cache
def get_knowledge_base() -> KnowledgeBase:
    return KnowledgeBase(get_settings())


@lru_cache
def get_llm_service() -> LLMService:
    return LLMService(get_settings())


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    kb = get_knowledge_base()
    return HealthResponse(
        status="ok",
        collection_count=kb.collection.count(),
        embedding_model=settings.embedding_model,
        llm_configured=get_llm_service().configured,
    )


@router.post("/documents", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    filename = file.filename or "unnamed"
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="上传文件为空")
    if len(content) > 30 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="文件不能超过 30 MB")
    try:
        sections = parse_document(filename, content)
        info = get_knowledge_base().add_document(filename, content, sections)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return UploadResponse(**info.model_dump(), message="文档切片并写入向量库成功")


@router.get("/documents", response_model=list[DocumentInfo])
def list_documents() -> list[DocumentInfo]:
    return get_knowledge_base().list_documents()


@router.delete("/documents/{document_id}")
def delete_document(document_id: str) -> dict[str, str]:
    get_knowledge_base().delete_document(document_id)
    return {"message": "文档已从知识库删除"}


@router.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    settings = get_settings()
    chunks = get_knowledge_base().search(
        request.fault_description, request.top_k or settings.top_k
    )
    try:
        advice, llm_used = get_llm_service().generate_advice(
            request.fault_description, chunks
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM 调用失败：{exc}") from exc
    return QueryResponse(
        fault_description=request.fault_description,
        advice=advice,
        references=chunks,
        llm_used=llm_used,
    )


@router.post("/reports", response_model=ReportResponse)
def create_report(request: ReportRequest) -> ReportResponse:
    filename, markdown = build_report(request)
    return ReportResponse(filename=filename, markdown=markdown)

