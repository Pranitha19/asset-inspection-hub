from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, SessionLocal, engine, get_db
from .models import Asset, Document, Inspection
from .schemas import (
    AssetCreate, AssetOut, AssetUpdate, DashboardSummary, DocumentOut,
    InspectionCreate, InspectionOut, InspectionStatusUpdate,
)
from .seed import seed_demo_data
from .storage import get_storage

@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.seed_demo_data:
        with SessionLocal() as db:
            seed_demo_data(db)
    yield


app = FastAPI(
    title="Asset Inspection Hub API",
    description="Portfolio API for tracking industrial assets, inspections, and documents.",
    version="1.0.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_CONTENT_TYPES = {
    "application/pdf", "image/png", "image/jpeg", "image/webp",
    "text/plain", "text/csv",
}


def get_asset_or_404(db: Session, asset_id: int) -> Asset:
    asset = db.get(Asset, asset_id)
    if asset is None:
        raise HTTPException(status_code=404, detail="Asset not found")
    return asset


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "storage_backend": settings.storage_backend}


@app.get("/api/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(db: Session = Depends(get_db)) -> DashboardSummary:
    def count(model, *criteria) -> int:
        query = db.query(func.count(model.id))
        for criterion in criteria:
            query = query.filter(criterion)
        return int(query.scalar() or 0)

    return DashboardSummary(
        total_assets=count(Asset),
        active_assets=count(Asset, Asset.status == "active"),
        high_risk_assets=count(Asset, Asset.risk_level.in_(["high", "critical"])),
        scheduled_inspections=count(Inspection, Inspection.status == "scheduled"),
        flagged_inspections=count(Inspection, Inspection.status == "flagged"),
        completed_inspections=count(Inspection, Inspection.status == "completed"),
        documents=count(Document),
    )


@app.get("/api/assets", response_model=list[AssetOut])
def list_assets(
    search: str | None = Query(default=None, max_length=120),
    status: str | None = None,
    risk_level: str | None = None,
    asset_type: str | None = None,
    db: Session = Depends(get_db),
) -> list[Asset]:
    query = db.query(Asset)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(
            Asset.tag.ilike(pattern), Asset.name.ilike(pattern),
            Asset.location.ilike(pattern), Asset.asset_type.ilike(pattern),
        ))
    if status:
        query = query.filter(Asset.status == status)
    if risk_level:
        query = query.filter(Asset.risk_level == risk_level)
    if asset_type:
        query = query.filter(Asset.asset_type == asset_type)
    return query.order_by(Asset.created_at.desc()).all()


@app.post("/api/assets", response_model=AssetOut, status_code=201)
def create_asset(payload: AssetCreate, db: Session = Depends(get_db)) -> Asset:
    asset = Asset(**payload.model_dump())
    db.add(asset)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="An asset with this tag already exists")
    db.refresh(asset)
    return asset


@app.get("/api/assets/{asset_id}", response_model=AssetOut)
def get_asset(asset_id: int, db: Session = Depends(get_db)) -> Asset:
    return get_asset_or_404(db, asset_id)


@app.patch("/api/assets/{asset_id}", response_model=AssetOut)
def update_asset(asset_id: int, payload: AssetUpdate, db: Session = Depends(get_db)) -> Asset:
    asset = get_asset_or_404(db, asset_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(asset, field, value)
    db.commit()
    db.refresh(asset)
    return asset


@app.delete("/api/assets/{asset_id}", status_code=204)
def delete_asset(asset_id: int, db: Session = Depends(get_db)) -> Response:
    asset = get_asset_or_404(db, asset_id)
    db.delete(asset)
    db.commit()
    return Response(status_code=204)


@app.get("/api/assets/{asset_id}/inspections", response_model=list[InspectionOut])
def list_inspections(asset_id: int, db: Session = Depends(get_db)) -> list[Inspection]:
    get_asset_or_404(db, asset_id)
    return (
        db.query(Inspection)
        .filter(Inspection.asset_id == asset_id)
        .order_by(Inspection.created_at.desc())
        .all()
    )


@app.post("/api/assets/{asset_id}/inspections", response_model=InspectionOut, status_code=201)
def create_inspection(
    asset_id: int, payload: InspectionCreate, db: Session = Depends(get_db)
) -> Inspection:
    get_asset_or_404(db, asset_id)
    inspection = Inspection(asset_id=asset_id, **payload.model_dump())
    if inspection.status == "completed":
        inspection.completed_at = datetime.now(timezone.utc)
    db.add(inspection)
    db.commit()
    db.refresh(inspection)
    return inspection


@app.patch("/api/inspections/{inspection_id}/status", response_model=InspectionOut)
def update_inspection_status(
    inspection_id: int, payload: InspectionStatusUpdate, db: Session = Depends(get_db)
) -> Inspection:
    inspection = db.get(Inspection, inspection_id)
    if inspection is None:
        raise HTTPException(status_code=404, detail="Inspection not found")
    inspection.status = payload.status
    if payload.findings is not None:
        inspection.findings = payload.findings
    inspection.completed_at = (
        datetime.now(timezone.utc) if payload.status == "completed" else None
    )
    db.commit()
    db.refresh(inspection)
    return inspection


@app.get("/api/assets/{asset_id}/documents", response_model=list[DocumentOut])
def list_documents(asset_id: int, db: Session = Depends(get_db)) -> list[Document]:
    get_asset_or_404(db, asset_id)
    return (
        db.query(Document)
        .filter(Document.asset_id == asset_id)
        .order_by(Document.created_at.desc())
        .all()
    )


@app.post("/api/assets/{asset_id}/documents", response_model=DocumentOut, status_code=201)
async def upload_document(
    asset_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)
) -> Document:
    get_asset_or_404(db, asset_id)
    content_type = file.content_type or "application/octet-stream"
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=415,
            detail="Only PDF, PNG, JPEG, WebP, plain text, and CSV uploads are allowed",
        )
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail="File exceeds the upload size limit")
    if not content:
        raise HTTPException(status_code=422, detail="Uploaded file is empty")

    storage = get_storage()
    filename = Path(file.filename or "document").name
    key = storage.save(filename, content, content_type)
    document = Document(
        asset_id=asset_id, filename=filename, content_type=content_type,
        size_bytes=len(content), storage_backend=storage.backend, storage_key=key,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


@app.get("/api/documents/{document_id}/download")
def download_document(document_id: int, db: Session = Depends(get_db)) -> Response:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    try:
        content = get_storage().read(document.storage_key)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Stored file not found")
    return Response(
        content=content,
        media_type=document.content_type,
        headers={"Content-Disposition": f'attachment; filename="{document.filename}"'},
    )
