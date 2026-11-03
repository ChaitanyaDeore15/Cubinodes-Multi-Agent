import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declared_attr
from app.core.database import Base


class TimeStampedModel(Base):
    """Abstract model providing UUID primary keys and audit timestamps."""
    __abstract__ = True

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True,
    )
    
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    
    updated_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class TenantScopedModel(TimeStampedModel):
    """Abstract model enforcing explicit tenant scoping on all entities."""
    __abstract__ = True

    @declared_attr
    def tenant_id(cls):
        return Column(
            String(36),
            nullable=False,
            index=True,
        )
