import math
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.memory import MemoryChunk, MemoryDocument
from app.ai.memory.embeddings import cosine_similarity, embed_text_local, tokenize


def _bm25_lite_score(query_tokens: List[str], doc_tokens: List[str], avg_len: float) -> float:
    if not query_tokens or not doc_tokens:
        return 0.0
    k1 = 1.5
    b = 0.75
    freq: Dict[str, int] = {}
    for t in doc_tokens:
        freq[t] = freq.get(t, 0) + 1
    dl = len(doc_tokens)
    score = 0.0
    for qt in set(query_tokens):
        tf = freq.get(qt, 0)
        if tf == 0:
            continue
        denom = tf + k1 * (1 - b + b * (dl / max(1.0, avg_len)))
        score += (tf * (k1 + 1)) / denom
    # Normalize smoothly into [0, 1]
    return score / (score + 1.5)


class HybridMemoryRetriever:
    """Tenant-isolated hybrid dense vector + BM25 sparse keyword retriever."""

    @staticmethod
    async def search(
        db: AsyncSession,
        *,
        tenant_id: str,
        query: str,
        top_k: int = 5,
        scopes: Optional[List[str]] = None,
        department_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        stmt = (
            select(MemoryChunk, MemoryDocument.title, MemoryDocument.source_type, MemoryDocument.original_filename)
            .join(MemoryDocument, MemoryChunk.document_id == MemoryDocument.id)
            .where(MemoryChunk.tenant_id == tenant_id)
        )
        if scopes:
            stmt = stmt.where(MemoryChunk.scope.in_(scopes))
        if department_id:
            stmt = stmt.where(
                (MemoryChunk.department_id == department_id) | (MemoryChunk.scope == "ENTERPRISE")
            )

        res = await db.execute(stmt)
        rows = res.all()
        if not rows:
            return []

        q_vec = embed_text_local(query)
        q_tokens = tokenize(query)
        doc_tokens_list = [tokenize(row[0].chunk_text) for row in rows]
        avg_len = sum(len(dt) for dt in doc_tokens_list) / max(1, len(doc_tokens_list))

        scored: List[Dict[str, Any]] = []
        for (chunk, title, source_type, filename), d_tokens in zip(rows, doc_tokens_list):
            dense = max(0.0, cosine_similarity(q_vec, chunk.embedding_json or []))
            sparse = _bm25_lite_score(q_tokens, d_tokens, avg_len)
            hybrid = round(0.5 * dense + 0.5 * sparse, 4)
            if hybrid > 0.01 or not q_tokens:
                scored.append(
                    {
                        "chunk_id": chunk.id,
                        "document_id": chunk.document_id,
                        "document_title": title,
                        "source_type": source_type,
                        "filename": filename,
                        "scope": chunk.scope,
                        "chunk_index": chunk.chunk_index,
                        "chunk_text": chunk.chunk_text,
                        "dense_score": round(dense, 4),
                        "sparse_score": round(sparse, 4),
                        "score": hybrid,
                    }
                )

        scored.sort(key=lambda x: x["score"], reverse=True)
        return scored[:top_k]
