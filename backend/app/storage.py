# Local storage is the default. GCS is only used when it is configured
# with STORAGE_BACKEND=gcs and a bucket name.

from pathlib import Path
from typing import Protocol
from uuid import uuid4

from .config import settings


class Storage(Protocol):
    backend: str

    def save(self, filename: str, content: bytes, content_type: str) -> str: ...
    def read(self, key: str) -> bytes: ...


class LocalStorage:
    backend = "local"

    def __init__(self, root: str):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, filename: str, content: bytes, content_type: str) -> str:
        safe_name = Path(filename).name.replace(" ", "-")
        key = f"{uuid4().hex}-{safe_name}"
        (self.root / key).write_bytes(content)
        return key

    def read(self, key: str) -> bytes:
        path = (self.root / Path(key).name).resolve()
        if self.root.resolve() not in path.parents:
            raise ValueError("Invalid storage key")
        return path.read_bytes()


class GCSStorage:
    backend = "gcs"

    def __init__(self, bucket_name: str):
        from google.cloud import storage  # imported lazily; optional at runtime

        self.bucket = storage.Client().bucket(bucket_name)

    def save(self, filename: str, content: bytes, content_type: str) -> str:
        safe_name = Path(filename).name.replace(" ", "-")
        key = f"asset-documents/{uuid4().hex}-{safe_name}"
        blob = self.bucket.blob(key)
        blob.upload_from_string(content, content_type=content_type)
        return key

    def read(self, key: str) -> bytes:
        return self.bucket.blob(key).download_as_bytes()


def get_storage() -> Storage:
    if settings.storage_backend == "gcs":
        if not settings.gcs_bucket:
            raise RuntimeError("GCS_BUCKET is required when STORAGE_BACKEND=gcs")
        return GCSStorage(settings.gcs_bucket)
    return LocalStorage(settings.local_storage_dir)
