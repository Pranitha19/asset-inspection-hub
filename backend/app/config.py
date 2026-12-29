import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./asset_inspection.db")
    storage_backend: str = os.getenv("STORAGE_BACKEND", "local").lower()
    local_storage_dir: str = os.getenv("LOCAL_STORAGE_DIR", "./uploads")
    gcs_bucket: str | None = os.getenv("GCS_BUCKET") or None
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
    seed_demo_data: bool = os.getenv("SEED_DEMO_DATA", "true").lower() == "true"
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    )


settings = Settings()
