import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///./test_asset_inspection.db"
os.environ["LOCAL_STORAGE_DIR"] = tempfile.mkdtemp(prefix="asset-hub-test-")
os.environ["SEED_DEMO_DATA"] = "false"

from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def test_health_and_empty_dashboard():
    assert client.get("/health").json()["status"] == "ok"
    summary = client.get("/api/dashboard/summary").json()
    assert summary["total_assets"] == 0


def test_asset_inspection_document_workflow():
    created = client.post("/api/assets", json={
        "tag": "pipe-9001", "name": "Demo Pipeline", "asset_type": "Pipeline",
        "location": "Austin Yard", "status": "active", "risk_level": "high",
    })
    assert created.status_code == 201
    asset = created.json()
    assert asset["tag"] == "PIPE-9001"

    duplicate = client.post("/api/assets", json={
        "tag": "PIPE-9001", "name": "Duplicate", "asset_type": "Pipeline",
        "location": "Austin Yard",
    })
    assert duplicate.status_code == 409

    search = client.get("/api/assets", params={"search": "demo", "risk_level": "high"})
    assert [item["id"] for item in search.json()] == [asset["id"]]

    inspection = client.post(f"/api/assets/{asset['id']}/inspections", json={
        "title": "Integrity check", "inspector": "Demo Inspector",
    })
    assert inspection.status_code == 201
    inspection_id = inspection.json()["id"]

    completed = client.patch(
        f"/api/inspections/{inspection_id}/status",
        json={"status": "completed", "findings": "No defects found."},
    )
    assert completed.status_code == 200
    assert completed.json()["completed_at"] is not None

    upload = client.post(
        f"/api/assets/{asset['id']}/documents",
        files={"file": ("report.txt", b"inspection report", "text/plain")},
    )
    assert upload.status_code == 201
    document = upload.json()
    assert document["storage_backend"] == "local"
    assert document["size_bytes"] == len(b"inspection report")

    download = client.get(f"/api/documents/{document['id']}/download")
    assert download.status_code == 200
    assert download.content == b"inspection report"

    summary = client.get("/api/dashboard/summary").json()
    assert summary["total_assets"] == 1
    assert summary["completed_inspections"] == 1
    assert summary["documents"] == 1


def test_validation_and_not_found():
    invalid = client.post("/api/assets", json={
        "tag": "X", "name": "Bad", "asset_type": "Pipeline",
        "location": "Austin", "risk_level": "unknown",
    })
    assert invalid.status_code == 422
    assert client.get("/api/assets/999999").status_code == 404
