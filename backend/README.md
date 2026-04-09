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
  - `POST /v1/closet/items`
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

## Notes

- The try-on provider is mocked (`MockHostedTryOnProvider`).
- Replace it with a real provider in `app/services/tryon_provider.py`.
- SQLite is used for local development.
