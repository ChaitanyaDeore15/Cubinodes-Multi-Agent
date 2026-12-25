from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.storage import get_storage_backend
from app.models.memory import MemoryDocument
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.common import APIResponse
from app.services.memory_service import MemoryService
from app.ai.memory.retriever import HybridMemoryRetriever
from app.api.deps import get_current_tenant, require_permission

router = APIRouter(prefix="/memory", tags=["Shared Business Memory & RAG"])


class TextDocumentCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    content: str = Field(..., min_length=5)
    filename: str = "note.md"
    scope: str = "ENTERPRISE"
    department_id: Optional[str] = None


class MemorySearchRequest(BaseModel):
    query: str = Field(..., min_length=1)
    top_k: int = Field(5, ge=1, le=20)
    scopes: Optional[List[str]] = None
    department_id: Optional[str] = None


def _serialize_doc(d: MemoryDocument) -> Dict[str, Any]:
    return {
        "id": d.id,
        "title": d.title,
        "scope": d.scope,
        "department_id": d.department_id,
        "source_type": d.source_type,
        "original_filename": d.original_filename,
        "storage_backend": d.storage_backend,
        "storage_uri": d.storage_uri,
        "byte_size": d.byte_size,
        "chunk_count": d.chunk_count,
        "metadata_json": d.metadata_json,
        "created_at": d.created_at,
    }


@router.get("/storage/status", response_model=APIResponse[Dict[str, Any]])
async def storage_status():
    backend = get_storage_backend()
    return APIResponse(data={"backend": backend.backend_name})


@router.get("/documents", response_model=APIResponse[List[Dict[str, Any]]])
async def list_documents(
    scope: Optional[str] = None,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    docs = await MemoryService.list_documents(db, tenant.id, scope=scope)
    return APIResponse(data=[_serialize_doc(d) for d in docs])


@router.post("/documents", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def create_text_document(
    payload: TextDocumentCreate,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:memory")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    doc = await MemoryService.ingest_document(
        db,
        tenant=tenant,
        user_id=user.id,
        title=payload.title,
        filename=payload.filename,
        raw_bytes=payload.content.encode("utf-8"),
        content_type="text/markdown",
        scope=payload.scope,
        department_id=payload.department_id,
    )
    return APIResponse(data=_serialize_doc(doc))


@router.post("/documents/upload", response_model=APIResponse[Dict[str, Any]], status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(""),
    scope: str = Form("ENTERPRISE"),
    department_id: Optional[str] = Form(None),
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:memory")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    raw = await file.read()
    doc = await MemoryService.ingest_document(
        db,
        tenant=tenant,
        user_id=user.id,
        title=title or (file.filename or "Uploaded Document"),
        filename=file.filename or "upload.txt",
        raw_bytes=raw,
        content_type=file.content_type or "application/octet-stream",
        scope=scope,
        department_id=department_id or None,
    )
    return APIResponse(data=_serialize_doc(doc))


@router.delete("/documents/{doc_id}", response_model=APIResponse[dict])
async def delete_document(
    doc_id: str,
    ctx: tuple[User, Tenant] = Depends(require_permission("manage:memory")),
    db: AsyncSession = Depends(get_db),
):
    user, tenant = ctx
    await MemoryService.delete_document(db, tenant.id, user.id, doc_id)
    return APIResponse(data={"deleted": True, "id": doc_id})


@router.post("/search", response_model=APIResponse[List[Dict[str, Any]]])
async def search_memory(
    payload: MemorySearchRequest,
    tenant: Tenant = Depends(get_current_tenant),
    db: AsyncSession = Depends(get_db),
):
    matches = await HybridMemoryRetriever.search(
        db,
        tenant_id=tenant.id,
        query=payload.query,
        top_k=payload.top_k,
        scopes=payload.scopes,
        department_id=payload.department_id,
    )
    return APIResponse(data=matches)
