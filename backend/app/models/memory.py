from sqlalchemy import Column, String, ForeignKey, Text, Integer, JSON
from sqlalchemy.orm import relationship
from app.models.base import TenantScopedModel


class MemoryDocument(TenantScopedModel):
    """Uploaded business document stored in S3-compatible object storage for RAG."""

    __tablename__ = "memory_documents"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    scope = Column(String(30), default="ENTERPRISE", nullable=False, index=True)  # ENTERPRISE, DEPARTMENT, AGENT_WORKING
    title = Column(String(255), nullable=False)
    source_type = Column(String(30), nullable=False)  # MARKDOWN, TEXT, CSV, JSON, PDF
    original_filename = Column(String(255), nullable=False)
    storage_uri = Column(String(500), nullable=False)
    storage_backend = Column(String(40), default="local_filesystem", nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    byte_size = Column(Integer, default=0, nullable=False)
    chunk_count = Column(Integer, default=0, nullable=False)
    metadata_json = Column(JSON, default=dict, nullable=False)
    uploaded_by_user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    chunks = relationship("MemoryChunk", back_populates="document", cascade="all, delete-orphan")


class MemoryChunk(TenantScopedModel):
    """Token-chunked text segment with portable dense embedding vector for hybrid retrieval."""

    __tablename__ = "memory_chunks"

    tenant_id = Column(String(36), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(String(36), ForeignKey("memory_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    scope = Column(String(30), default="ENTERPRISE", nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    token_count = Column(Integer, default=0, nullable=False)
    embedding_model = Column(String(80), default="local-tfidf-hash-v1", nullable=False)
    embedding_json = Column(JSON, default=list, nullable=False)
    chunk_metadata = Column(JSON, default=dict, nullable=False)

    document = relationship("MemoryDocument", back_populates="chunks")
