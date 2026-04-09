# Wardrobe Virtual Try-On Backend (MVP)

## Quickstart

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

API docs: `http://127.0.0.1:8000/docs`

## What is implemented

- Required MVP endpoints:
  - `POST /v1/users/body-photo`
  - `POST /v1/users/body-photo/upload` (multipart image upload)
  - `POST /v1/closet/items`
  - `POST /v1/closet/items/upload` (multipart image upload)
  - `GET /v1/closet/items`
  - `POST /v1/outfits/generate`
  - `POST /v1/tryon/render`
  - `GET /v1/tryon/{job_id}`
  - `GET /v1/history`
  - `POST /v1/subscription/checkout`
- Async try-on worker using background tasks and a provider adapter.
- Rule-based outfit generation + heuristic AI ranking.
- Freemium quota enforcement and subscription upgrades.
- Moderation checks, observability metrics, 30-day retention cleanup endpoint.
- Account deletion endpoint for immediate data removal.

## Upload/Storage (scalable-by-design)

- Image uploads are handled as multipart files and stored through a storage adapter interface.
- Default backend is local filesystem for development.
- Configure these env vars for deployment:
  - `STORAGE_BACKEND` (`local` or `s3`)
  - `UPLOAD_DIR` (default `./uploads`)
  - `PUBLIC_UPLOAD_BASE_URL` (default `http://127.0.0.1:8000/uploads`)
  - `S3_BUCKET` (required when `STORAGE_BACKEND=s3`)
  - `S3_REGION` (default `us-east-1`)
  - `S3_PREFIX` (default `wardrobe`)
  - `S3_PUBLIC_BASE_URL` (optional CDN/custom-domain base URL)
- The adapter is in `app/services/storage.py` and can be swapped for S3/GCS without changing API handlers.

## Scalability Notes

- DB connection health checking is enabled (`pool_pre_ping=True`) for resilient long-running workers.
- Use PostgreSQL (`DATABASE_URL=postgresql+psycopg://...`) in production instead of SQLite.
- Keep API stateless and run multiple replicas behind a load balancer.
- Move try-on jobs to an external queue/worker runtime for high throughput.

## Notes

- The try-on provider is mocked (`MockHostedTryOnProvider`).
- Replace it with a real provider in `app/services/tryon_provider.py`.
- SQLite is used for local development.
