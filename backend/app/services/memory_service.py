from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.storage import build_storage_key, compute_content_hash, get_storage_backend
from app.core.prompt_guard import scan_text
from app.core.config import settings
from app.core.exceptions import EntityNotFoundException, PromptInjectionDetectedException
from app.models.memory import MemoryChunk, MemoryDocument
from app.models.tenant import Tenant
from app.ai.memory.embeddings import chunk_text, embed_text_local, extract_text_from_bytes
from app.services.audit_service import AuditService
from app.services.quota_service import QuotaService


class MemoryService:
    @staticmethod
    async def ingest_document(
        db: AsyncSession,
        *,
        tenant: Tenant,
        user_id: Optional[str],
        title: str,
        filename: str,
        raw_bytes: bytes,
        content_type: str = "text/plain",
        scope: str = "ENTERPRISE",
        department_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MemoryDocument:
        await QuotaService.enforce_quota(db, tenant, "documents", increment=1)
        await QuotaService.enforce_quota(db, tenant, "storage_bytes", increment=len(raw_bytes))

        extracted_text, source_type = extract_text_from_bytes(filename, raw_bytes)

        # Inspect uploaded document text for embedded prompt injections
        guard = scan_text(extracted_text[:20_000])
        if not guard.is_safe and settings.PROMPT_INJECTION_BLOCKING:
            await AuditService.log(
                db,
                tenant_id=tenant.id,
                user_id=user_id,
                action="DOCUMENT_PROMPT_INJECTION_FLAGGED",
                target_entity="MemoryDocument",
                diff_payload={"filename": filename, "matched_rules": guard.matched_rules},
            )
            # Sanitize delimiter escapes rather than crashing legitimate security docs unless severe
            if "system_prompt_override" in guard.matched_rules or "approval_bypass_attempt" in guard.matched_rules:
                raise PromptInjectionDetectedException(guard.matched_rules)

        content_hash = compute_content_hash(raw_bytes)
        storage_key, safe_name = build_storage_key(filename, content_hash)
        storage = get_storage_backend()
        storage_uri = storage.put_object(tenant.id, storage_key, raw_bytes, content_type)

        chunks = chunk_text(guard.sanitized_text or extracted_text)

        doc = MemoryDocument(
            tenant_id=tenant.id,
            department_id=department_id if scope == "DEPARTMENT" else None,
            scope=scope.upper(),
            title=title or safe_name,
            source_type=source_type,
            original_filename=safe_name,
            storage_uri=storage_uri,
            storage_backend=storage.backend_name,
            content_hash=content_hash,
            byte_size=len(raw_bytes),
            chunk_count=len(chunks),
            metadata_json={
                **(metadata or {}),
                "injection_risk_score": guard.risk_score,
                "flagged_rules": guard.matched_rules,
            },
            uploaded_by_user_id=user_id,
        )
        db.add(doc)
        await db.flush()

        for idx, (c_text, tok_count) in enumerate(chunks):
            db.add(
                MemoryChunk(
                    tenant_id=tenant.id,
                    document_id=doc.id,
                    department_id=doc.department_id,
                    scope=doc.scope,
                    chunk_index=idx,
                    chunk_text=c_text,
                    token_count=tok_count,
                    embedding_model="local-tfidf-hash-v1",
                    embedding_json=embed_text_local(c_text),
                    chunk_metadata={"title": doc.title, "source_type": source_type},
                )
            )

        await QuotaService.record_usage(db, tenant.id, documents=1, storage_bytes=len(raw_bytes))
        await AuditService.log(
            db,
            tenant_id=tenant.id,
            user_id=user_id,
            action="DOCUMENT_INGESTED",
            target_entity="MemoryDocument",
            target_id=doc.id,
            diff_payload={"title": doc.title, "scope": doc.scope, "chunks": len(chunks), "storage": storage.backend_name},
        )
        await db.commit()
        await db.refresh(doc)
        return doc

    @staticmethod
    async def list_documents(
        db: AsyncSession, tenant_id: str, scope: Optional[str] = None
    ) -> List[MemoryDocument]:
        stmt = select(MemoryDocument).where(MemoryDocument.tenant_id == tenant_id)
        if scope:
            stmt = stmt.where(MemoryDocument.scope == scope.upper())
        stmt = stmt.order_by(MemoryDocument.created_at.desc())
        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def delete_document(db: AsyncSession, tenant_id: str, user_id: Optional[str], doc_id: str) -> None:
        res = await db.execute(
            select(MemoryDocument).where(MemoryDocument.id == doc_id, MemoryDocument.tenant_id == tenant_id)
        )
        doc = res.scalars().first()
        if not doc:
            raise EntityNotFoundException("MemoryDocument", doc_id)

        storage = get_storage_backend()
        try:
            storage.delete_object(doc.storage_uri, tenant_id)
        except Exception:
            pass

        await db.delete(doc)
        await AuditService.log(
            db,
            tenant_id=tenant_id,
            user_id=user_id,
            action="DOCUMENT_DELETED",
            target_entity="MemoryDocument",
            target_id=doc_id,
            diff_payload={"title": doc.title},
        )
        await db.commit()
