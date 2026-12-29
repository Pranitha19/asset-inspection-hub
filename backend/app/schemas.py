from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AssetStatus = Literal["active", "maintenance", "retired"]
RiskLevel = Literal["low", "medium", "high", "critical"]
InspectionStatus = Literal["scheduled", "in_progress", "completed", "flagged", "cancelled"]


class AssetCreate(BaseModel):
    tag: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=2, max_length=160)
    asset_type: str = Field(min_length=2, max_length=80)
    location: str = Field(min_length=2, max_length=160)
    status: AssetStatus = "active"
    risk_level: RiskLevel = "medium"
    description: str | None = Field(default=None, max_length=2000)

    @field_validator("tag")
    @classmethod
    def normalize_tag(cls, value: str) -> str:
        return value.strip().upper()


class AssetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    asset_type: str | None = Field(default=None, min_length=2, max_length=80)
    location: str | None = Field(default=None, min_length=2, max_length=160)
    status: AssetStatus | None = None
    risk_level: RiskLevel | None = None
    description: str | None = Field(default=None, max_length=2000)


class AssetOut(AssetCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


class InspectionCreate(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    inspector: str = Field(min_length=2, max_length=120)
    status: InspectionStatus = "scheduled"
    findings: str | None = Field(default=None, max_length=4000)
    scheduled_for: datetime | None = None


class InspectionStatusUpdate(BaseModel):
    status: InspectionStatus
    findings: str | None = Field(default=None, max_length=4000)


class InspectionOut(InspectionCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    asset_id: int
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    asset_id: int
    filename: str
    content_type: str
    size_bytes: int
    storage_backend: str
    storage_key: str
    created_at: datetime


class DashboardSummary(BaseModel):
    total_assets: int
    active_assets: int
    high_risk_assets: int
    scheduled_inspections: int
    flagged_inspections: int
    completed_inspections: int
    documents: int
