# Asset Inspection Hub

I built this recently as a portfolio project to practice a full-stack workflow around asset inspections. You can add assets, record inspections and findings, and attach supporting documents or photos.

The frontend is React with TypeScript. The backend is Python with FastAPI and SQLAlchemy. Files are stored on the local filesystem by default; I also added a Google Cloud Storage adapter that can be enabled through configuration. GCS is not enabled in the default setup, and this is not a deployed production system.

## What it does

- Dashboard with asset, risk, inspection, and document counts
- Asset create, edit, delete, search, and filters for status and risk
- Inspections for each asset, with scheduled, in-progress, completed, flagged, and cancelled states
- Findings recorded when an inspection is completed or flagged
- Document and image uploads with file-type and size checks
- Demo data on first run, so the screens are not empty

I used SQLite for local development to keep setup simple. The database connection can be changed to PostgreSQL with `DATABASE_URL`.

## Run it

With Docker:

```bash
docker compose up --build
```

Then open http://localhost:5173. The API health check is at http://localhost:8000/health, and FastAPI's API docs are at http://localhost:8000/docs.

Without Docker, run the backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

And the frontend in another terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` and `/health` to the backend on port 8000.

## Configuration

`.env.example` shows the available settings. The main ones are:

- `DATABASE_URL` — defaults to a local SQLite database
- `STORAGE_BACKEND` — `local` by default, or `gcs`
- `LOCAL_STORAGE_DIR` — where uploaded files go in local mode
- `GCS_BUCKET` — required when using GCS
- `SEED_DEMO_DATA` — set to `false` to start with an empty database
- `MAX_UPLOAD_BYTES` — upload size limit

To try GCS, set `STORAGE_BACKEND=gcs` and `GCS_BUCKET` to your bucket name, with Google credentials available through your normal Google Cloud setup. Do not commit credential files.

## API

| Method | Endpoint | Use |
| --- | --- | --- |
| `GET` | `/health` | Health check and active storage backend |
| `GET` | `/api/dashboard/summary` | Dashboard counts |
| `GET` | `/api/assets?search=&status=&risk_level=` | Search and filter assets |
| `POST` | `/api/assets` | Create an asset |
| `GET` | `/api/assets/{id}` | Get one asset |
| `PATCH` | `/api/assets/{id}` | Update an asset |
| `DELETE` | `/api/assets/{id}` | Delete an asset and its records |
| `GET` | `/api/assets/{id}/inspections` | List inspections for an asset |
| `POST` | `/api/assets/{id}/inspections` | Add an inspection |
| `PATCH` | `/api/inspections/{id}/status` | Update inspection status and findings |
| `GET` | `/api/assets/{id}/documents` | List document metadata |
| `POST` | `/api/assets/{id}/documents` | Upload a document or image |
| `GET` | `/api/documents/{id}/download` | Download a stored document |

## Tests

```bash
cd backend
pip install -r requirements-dev.txt
pytest -q
```

```bash
cd frontend
npm install
npm run build
```

The backend tests cover asset creation, duplicate tags, search and filtering, inspection completion, document upload and download, and a few validation and not-found cases.

## Notes and next steps

Uploads are checked by size and content type (PDF, PNG, JPEG, WebP, text, and CSV), and stored files get UUID names so uploads do not overwrite each other. The original filename is kept as metadata.

If I continued this project, I would add login and role-based access first, then audit history for inspection changes, signed download URLs for GCS, and database migrations with Alembic.
