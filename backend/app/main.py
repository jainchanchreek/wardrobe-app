import json
import time
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import (
    BodyPhoto,
    ClosetItem,
    GarmentCategory,
    JobStatus,
    OutfitCandidate,
    SubscriptionTier,
    TryOnJob,
    TryOnResult,
    User,
)
from .schemas import (
    APIMessage,
    BodyPhotoInput,
    BodyPhotoOut,
    ClosetItemInput,
    ClosetItemOut,
    HistoryItemOut,
    OutfitCandidateOut,
    OutfitGenerateRequest,
    SubscriptionCheckoutRequest,
    TryOnJobStatusOut,
    TryOnRenderRequest,
    UserCreate,
    UserOut,
)
from .settings import settings
from .services.metrics import metrics_store
from .services.moderation import is_safe_content, validate_image_url, validate_upload
from .services.outfits import top_ranked_outfits
from .services.storage import LocalStorageBackend, get_storage_backend
from .services.tryon_provider import MockHostedTryOnProvider
from .services.usage import check_and_increment_tryon_quota, get_or_create_subscription

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Wardrobe Virtual Try-On API", version="0.1.0")
provider = MockHostedTryOnProvider()
storage = get_storage_backend()

if isinstance(storage, LocalStorageBackend):
    app.mount("/uploads", StaticFiles(directory=Path(settings.UPLOAD_DIR)), name="uploads")


def get_or_create_user(db: Session, email: str) -> User:
    user = db.query(User).filter(User.email == email).first()
    if user:
        return user
    user = User(email=email)
    db.add(user)
    db.commit()
    db.refresh(user)
    get_or_create_subscription(db, user.id)
    return user


@app.post("/v1/users", response_model=UserOut)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    user = get_or_create_user(db, payload.email)
    return UserOut(id=user.id, email=user.email)


@app.post("/v1/users/body-photo", response_model=BodyPhotoOut)
def upload_body_photo(payload: BodyPhotoInput, db: Session = Depends(get_db)):
    if not validate_image_url(payload.image_url) or not is_safe_content(payload.image_url):
        raise HTTPException(status_code=400, detail="unsupported_or_unsafe_image")

    user = get_or_create_user(db, payload.user_email)
    photo = BodyPhoto(user_id=user.id, image_url=payload.image_url)
    db.add(photo)
    db.commit()
    db.refresh(photo)

    metrics_store.track_upload()
    metrics_store.track_dau(user.id)
    return BodyPhotoOut(id=photo.id, image_url=photo.image_url, created_at=photo.created_at)


@app.post("/v1/users/body-photo/upload", response_model=BodyPhotoOut)
async def upload_body_photo_file(
    user_email: str = Form(...),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await image.read()
    if not validate_upload(image.content_type, content, image.filename):
        raise HTTPException(status_code=400, detail="unsupported_or_unsafe_image")

    stored = storage.store_bytes(
        content=content,
        folder="body-photos",
        filename=image.filename or "body.jpg",
    )

    user = get_or_create_user(db, user_email)
    photo = BodyPhoto(user_id=user.id, image_url=stored.public_url)
    db.add(photo)
    db.commit()
    db.refresh(photo)

    metrics_store.track_upload()
    metrics_store.track_dau(user.id)
    return BodyPhotoOut(id=photo.id, image_url=photo.image_url, created_at=photo.created_at)


@app.post("/v1/closet/items", response_model=ClosetItemOut)
def create_closet_item(payload: ClosetItemInput, db: Session = Depends(get_db)):
    if not validate_image_url(payload.image_url) or not is_safe_content(payload.image_url):
        raise HTTPException(status_code=400, detail="unsupported_or_unsafe_image")

    user = get_or_create_user(db, payload.user_email)
    item = ClosetItem(
        user_id=user.id,
        image_url=payload.image_url,
        category=payload.category,
        color=payload.color,
        style_tags=",".join(payload.style_tags),
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    metrics_store.track_upload()
    metrics_store.track_dau(user.id)
    return ClosetItemOut(
        id=item.id,
        image_url=item.image_url,
        category=item.category,
        color=item.color,
        style_tags=payload.style_tags,
    )


@app.post("/v1/closet/items/upload", response_model=ClosetItemOut)
async def create_closet_item_upload(
    user_email: str = Form(...),
    category: str = Form(...),
    color: str | None = Form(None),
    style_tags: str | None = Form(None),
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await image.read()
    if not validate_upload(image.content_type, content, image.filename):
        raise HTTPException(status_code=400, detail="unsupported_or_unsafe_image")

    try:
        parsed_category = GarmentCategory(category)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="invalid_category") from exc

    tags = []
    if style_tags:
        tags = [t.strip() for t in style_tags.split(",") if t.strip()]

    stored = storage.store_bytes(
        content=content,
        folder="closet-items",
        filename=image.filename or "item.jpg",
    )
    user = get_or_create_user(db, user_email)
    item = ClosetItem(
        user_id=user.id,
        image_url=stored.public_url,
        category=parsed_category,
        color=color,
        style_tags=",".join(tags),
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    metrics_store.track_upload()
    metrics_store.track_dau(user.id)
    return ClosetItemOut(
        id=item.id,
        image_url=item.image_url,
        category=item.category,
        color=item.color,
        style_tags=tags,
    )


@app.get("/v1/closet/items", response_model=list[ClosetItemOut])
def list_closet_items(user_email: str, db: Session = Depends(get_db)):
    user = get_or_create_user(db, user_email)
    items = db.query(ClosetItem).filter(ClosetItem.user_id == user.id).order_by(ClosetItem.id.desc()).all()
    metrics_store.track_dau(user.id)
    return [
        ClosetItemOut(
            id=i.id,
            image_url=i.image_url,
            category=i.category,
            color=i.color,
            style_tags=[s for s in i.style_tags.split(",") if s],
        )
        for i in items
    ]


@app.post("/v1/outfits/generate", response_model=list[OutfitCandidateOut])
def generate_outfits(payload: OutfitGenerateRequest, db: Session = Depends(get_db)):
    user = get_or_create_user(db, payload.user_email)
    items = db.query(ClosetItem).filter(ClosetItem.user_id == user.id).all()
    ranked = top_ranked_outfits(items, payload.occasion, payload.weather)

    results: list[OutfitCandidateOut] = []
    for outfit, score in ranked:
        item_ids = [i.id for i in outfit]
        db.add(
            OutfitCandidate(
                user_id=user.id,
                item_ids_csv=",".join(str(x) for x in item_ids),
                ai_score=score,
            )
        )
        results.append(OutfitCandidateOut(item_ids=item_ids, ai_score=score))

    db.commit()
    metrics_store.track_dau(user.id)
    return results


def _process_tryon_job(job_id: int) -> None:
    db = next(get_db())
    try:
        job = db.query(TryOnJob).filter(TryOnJob.id == job_id).first()
        if not job:
            return

        start = time.time()
        job.status = JobStatus.PROCESSING
        job.started_at = datetime.utcnow()
        db.commit()

        body_photo = db.query(BodyPhoto).filter(BodyPhoto.id == job.body_photo_id).first()
        item_ids = [int(x) for x in job.outfit_item_ids_csv.split(",") if x]
        items = db.query(ClosetItem).filter(ClosetItem.id.in_(item_ids)).all()

        provider_result = provider.render_tryon(
            body_photo.image_url,
            [i.image_url for i in items],
            options={"target": "mvp", "quality": "balanced"},
        )

        if provider_result.status != "succeeded":
            job.status = JobStatus.FAILED
            job.error_code = "provider_failed"
            job.finished_at = datetime.utcnow()
            db.commit()
            metrics_store.track_render_fail()
            return

        result = TryOnResult(
            tryon_job_id=job.id,
            result_image_url=provider_result.output_image,
            provider_metadata=json.dumps(provider_result.provider_metadata),
        )
        db.add(result)

        job.status = JobStatus.SUCCEEDED
        job.finished_at = datetime.utcnow()
        db.commit()

        elapsed = time.time() - start
        metrics_store.track_render_success(elapsed)
    except Exception:
        job = db.query(TryOnJob).filter(TryOnJob.id == job_id).first()
        if job:
            job.status = JobStatus.FAILED
            job.error_code = "internal_error"
            job.finished_at = datetime.utcnow()
            db.commit()
        metrics_store.track_render_fail()
    finally:
        db.close()


@app.post("/v1/tryon/render", response_model=TryOnJobStatusOut)
def create_tryon_job(
    payload: TryOnRenderRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    user = get_or_create_user(db, payload.user_email)
    metrics_store.track_dau(user.id)

    body_photo = (
        db.query(BodyPhoto)
        .filter(BodyPhoto.id == payload.body_photo_id, BodyPhoto.user_id == user.id)
        .first()
    )
    if body_photo is None:
        raise HTTPException(status_code=404, detail="body_photo_not_found")

    if not check_and_increment_tryon_quota(db, user.id):
        raise HTTPException(status_code=429, detail="daily_tryon_limit_reached")

    if not payload.outfit_item_ids:
        raise HTTPException(status_code=400, detail="outfit_item_ids_required")

    found_items = (
        db.query(ClosetItem)
        .filter(ClosetItem.user_id == user.id, ClosetItem.id.in_(payload.outfit_item_ids))
        .all()
    )
    if len(found_items) != len(set(payload.outfit_item_ids)):
        raise HTTPException(status_code=400, detail="invalid_outfit_items")

    job = TryOnJob(
        user_id=user.id,
        body_photo_id=payload.body_photo_id,
        outfit_item_ids_csv=",".join(str(i) for i in payload.outfit_item_ids),
        status=JobStatus.PENDING,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(_process_tryon_job, job.id)

    return TryOnJobStatusOut(job_id=job.id, status=job.status, eta_seconds=8)


@app.get("/v1/tryon/{job_id}", response_model=TryOnJobStatusOut)
def get_tryon_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(TryOnJob).filter(TryOnJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="job_not_found")

    result_image_url = None
    if job.result:
        result_image_url = job.result.result_image_url

    return TryOnJobStatusOut(
        job_id=job.id,
        status=job.status,
        result_image_url=result_image_url,
        error_code=job.error_code,
    )


@app.get("/v1/history", response_model=list[HistoryItemOut])
def get_history(user_email: str, db: Session = Depends(get_db)):
    user = get_or_create_user(db, user_email)
    rows = (
        db.query(TryOnResult)
        .join(TryOnJob, TryOnResult.tryon_job_id == TryOnJob.id)
        .filter(TryOnJob.user_id == user.id)
        .order_by(TryOnResult.id.desc())
        .all()
    )
    metrics_store.track_dau(user.id)
    return [
        HistoryItemOut(job_id=row.tryon_job_id, result_image_url=row.result_image_url, created_at=row.created_at)
        for row in rows
    ]


@app.post("/v1/subscription/checkout", response_model=APIMessage)
def checkout(payload: SubscriptionCheckoutRequest, db: Session = Depends(get_db)):
    user = get_or_create_user(db, payload.user_email)
    sub = get_or_create_subscription(db, user.id)

    if payload.tier.lower() == "pro":
        sub.tier = SubscriptionTier.PRO
        sub.daily_tryon_limit = 50
    else:
        sub.tier = SubscriptionTier.FREE
        sub.daily_tryon_limit = 5

    db.commit()
    return APIMessage(message=f"subscription_updated_to_{sub.tier.value}")


@app.delete("/v1/users/{user_id}", response_model=APIMessage)
def delete_user_data(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="user_not_found")

    db.query(TryOnResult).filter(
        TryOnResult.tryon_job_id.in_(
            db.query(TryOnJob.id).filter(TryOnJob.user_id == user_id)
        )
    ).delete(synchronize_session=False)
    db.query(TryOnJob).filter(TryOnJob.user_id == user_id).delete(synchronize_session=False)
    db.query(OutfitCandidate).filter(OutfitCandidate.user_id == user_id).delete(synchronize_session=False)
    db.query(ClosetItem).filter(ClosetItem.user_id == user_id).delete(synchronize_session=False)
    db.query(BodyPhoto).filter(BodyPhoto.user_id == user_id).delete(synchronize_session=False)
    db.delete(user)
    db.commit()

    return APIMessage(message="user_data_deleted")


@app.post("/internal/cleanup/retention", response_model=APIMessage)
def cleanup_retention(db: Session = Depends(get_db)):
    cutoff = datetime.utcnow() - timedelta(days=30)

    stale_photos = db.query(BodyPhoto).filter(BodyPhoto.created_at < cutoff).all()
    stale_jobs = db.query(TryOnJob).filter(TryOnJob.created_at < cutoff).all()

    for photo in stale_photos:
        db.delete(photo)
    for job in stale_jobs:
        if job.result:
            db.delete(job.result)
        db.delete(job)

    db.commit()
    return APIMessage(message="retention_cleanup_completed")


@app.get("/internal/metrics")
def metrics_snapshot():
    return {
        "upload_success": metrics_store.upload_success,
        "render_success": metrics_store.render_success,
        "render_fail": metrics_store.render_fail,
        "render_latency_p50": metrics_store.p50(),
        "render_latency_p95": metrics_store.p95(),
        "daily_active_users": len(metrics_store.daily_active_users),
    }
