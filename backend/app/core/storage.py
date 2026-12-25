import hashlib
import logging
import re
from pathlib import Path
from typing import Protocol, Tuple
from app.core.config import settings

logger = logging.getLogger(__name__)


class DocumentStorageBackend(Protocol):
    backend_name: str

    def put_object(self, tenant_id: str, key: str, data: bytes, content_type: str) -> str: ...
    def get_object(self, uri: str, tenant_id: str) -> bytes: ...
    def delete_object(self, uri: str, tenant_id: str) -> bool: ...


def _safe_filename(filename: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", filename)
    return cleaned[:120] or "document.bin"


class LocalObjectStorage:
    """Tenant-isolated local object store fallback when S3/MinIO is not configured."""

    backend_name = "local_filesystem"

    def __init__(self, root_dir: str):
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe_path(self, tenant_id: str, relative_name: str) -> Path:
        safe_tenant = re.sub(r"[^a-zA-Z0-9_-]", "", tenant_id)
        tenant_dir = (self.root / safe_tenant).resolve()
        tenant_dir.mkdir(parents=True, exist_ok=True)
        target = (tenant_dir / relative_name).resolve()
        if not str(target).startswith(str(tenant_dir)):
            raise ValueError("Path traversal detected in storage key.")
        return target

    def put_object(self, tenant_id: str, key: str, data: bytes, content_type: str) -> str:
        safe_key = _safe_filename(key)
        target = self._resolve_safe_path(tenant_id, safe_key)
        target.write_bytes(data)
        return f"local://{tenant_id}/{safe_key}"

    def get_object(self, uri: str, tenant_id: str) -> bytes:
        prefix = f"local://{tenant_id}/"
        if not uri.startswith(prefix):
            raise PermissionError("Storage URI does not belong to active tenant.")
        rel = uri[len(prefix):]
        target = self._resolve_safe_path(tenant_id, rel)
        return target.read_bytes()

    def delete_object(self, uri: str, tenant_id: str) -> bool:
        prefix = f"local://{tenant_id}/"
        if not uri.startswith(prefix):
            raise PermissionError("Storage URI does not belong to active tenant.")
        rel = uri[len(prefix):]
        target = self._resolve_safe_path(tenant_id, rel)
        if target.exists():
            target.unlink()
            return True
        return False


class S3ObjectStorage:
    """S3-compatible object store (AWS S3 / MinIO / Cloudflare R2)."""

    backend_name = "s3"

    def __init__(self) -> None:
        import boto3
        self.bucket = settings.S3_BUCKET_NAME or ""
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY,
            region_name=settings.S3_REGION,
        )

    def put_object(self, tenant_id: str, key: str, data: bytes, content_type: str) -> str:
        object_key = f"{tenant_id}/{_safe_filename(key)}"
        self.client.put_object(
            Bucket=self.bucket,
            Key=object_key,
            Body=data,
            ContentType=content_type,
        )
        return f"s3://{self.bucket}/{object_key}"

    def get_object(self, uri: str, tenant_id: str) -> bytes:
        prefix = f"s3://{self.bucket}/{tenant_id}/"
        if not uri.startswith(prefix):
            raise PermissionError("S3 URI does not belong to active tenant.")
        object_key = uri[len(f"s3://{self.bucket}/"):]
        obj = self.client.get_object(Bucket=self.bucket, Key=object_key)
        return obj["Body"].read()

    def delete_object(self, uri: str, tenant_id: str) -> bool:
        prefix = f"s3://{self.bucket}/{tenant_id}/"
        if not uri.startswith(prefix):
            raise PermissionError("S3 URI does not belong to active tenant.")
        object_key = uri[len(f"s3://{self.bucket}/"):]
        self.client.delete_object(Bucket=self.bucket, Key=object_key)
        return True


def get_storage_backend() -> DocumentStorageBackend:
    if settings.S3_BUCKET_NAME and settings.S3_ACCESS_KEY_ID and settings.S3_SECRET_ACCESS_KEY:
        try:
            return S3ObjectStorage()
        except Exception as exc:
            logger.warning("Failed to initialize S3 storage (%s); falling back to local store.", exc)
    return LocalObjectStorage(settings.LOCAL_STORAGE_DIR)


def compute_content_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def build_storage_key(filename: str, content_hash: str) -> Tuple[str, str]:
    safe = _safe_filename(filename)
    return f"{content_hash[:12]}_{safe}", safe
