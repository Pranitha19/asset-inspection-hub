from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .models import Asset, Inspection


def seed_demo_data(db: Session) -> None:
    if db.query(Asset).first():
        return
    now = datetime.now(timezone.utc)
    assets = [
        Asset(tag="PIPE-1001", name="North Segment Pipeline", asset_type="Pipeline",
              location="Austin Yard A", status="active", risk_level="high",
              description="Demo pipeline segment used for inspection workflow examples."),
        Asset(tag="TANK-2040", name="Storage Tank 2040", asset_type="Storage Tank",
              location="Houston Terminal 2", status="active", risk_level="medium",
              description="Demo above-ground storage tank with scheduled integrity checks."),
        Asset(tag="VALVE-778", name="Isolation Valve 778", asset_type="Valve",
              location="Austin Yard B", status="maintenance", risk_level="critical",
              description="Demo valve flagged for follow-up after pressure testing."),
        Asset(tag="PUMP-310", name="Transfer Pump 310", asset_type="Pump",
              location="Houston Terminal 1", status="active", risk_level="low",
              description="Demo transfer pump in routine service."),
    ]
    db.add_all(assets)
    db.flush()
    db.add_all([
        Inspection(asset_id=assets[0].id, title="Annual integrity inspection",
                   inspector="Demo Inspector", status="scheduled",
                   scheduled_for=now + timedelta(days=7)),
        Inspection(asset_id=assets[2].id, title="Pressure test follow-up",
                   inspector="Demo Inspector", status="flagged",
                   findings="Demo finding: recheck seal after maintenance window."),
        Inspection(asset_id=assets[1].id, title="External visual inspection",
                   inspector="Demo Inspector", status="completed",
                   findings="Demo finding: no visible corrosion; continue routine monitoring.",
                   completed_at=now - timedelta(days=3)),
    ])
    db.commit()
