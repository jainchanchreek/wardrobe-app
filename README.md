# Wardrobe Virtual Try-On MVP

This repository contains a full MVP scaffold for a closet-first virtual try-on app.

- Backend API: `/Users/chancjai/wardrobe-app/backend`
- iOS SwiftUI client skeleton: `/Users/chancjai/wardrobe-app/ios/WardrobeApp`

## Backend Quickstart

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open API docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Run tests:

```bash
cd backend
source .venv/bin/activate
pytest -q
```

## Production Readiness Defaults

- Cloud-ready storage abstraction with `local`/`s3` backend switch (`STORAGE_BACKEND`).
- Multipart image upload endpoints for body photo and closet items.
- Async try-on jobs with polling API.
- iOS app can be tested fully on iOS Simulator on Mac (no physical device required).
