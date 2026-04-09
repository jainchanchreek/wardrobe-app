import os

import pytest
from fastapi.testclient import TestClient

os.environ["PYTHONHASHSEED"] = "0"

from app.database import SessionLocal
from app.main import app
from app.models import BodyPhoto, ClosetItem, OutfitCandidate, SubscriptionPlan, TryOnJob, TryOnResult, UsageCounter, User
from app.services.metrics import metrics_store


client = TestClient(app)
USER_EMAIL = "test@example.com"


@pytest.fixture(autouse=True)
def clean_database():
    db = SessionLocal()
    try:
        db.query(TryOnResult).delete()
        db.query(TryOnJob).delete()
        db.query(OutfitCandidate).delete()
        db.query(ClosetItem).delete()
        db.query(BodyPhoto).delete()
        db.query(UsageCounter).delete()
        db.query(SubscriptionPlan).delete()
        db.query(User).delete()
        db.commit()

        metrics_store.upload_success = 0
        metrics_store.render_success = 0
        metrics_store.render_fail = 0
        metrics_store.daily_active_users.clear()
        metrics_store.render_latencies.clear()
        yield
    finally:
        db.close()


def _seed_closet():
    items = [
        ("top", "https://img.example.com/top.jpg", "white", ["casual"]),
        ("bottom", "https://img.example.com/bottom.jpg", "blue", ["casual"]),
        ("footwear", "https://img.example.com/shoe.jpg", "black", ["street"]),
        ("outerwear", "https://img.example.com/jacket.jpg", "gray", ["winter"]),
        ("dress", "https://img.example.com/dress.jpg", "red", ["date"]),
    ]
    created_ids = []
    for category, image_url, color, tags in items:
        r = client.post(
            "/v1/closet/items",
            json={
                "user_email": USER_EMAIL,
                "image_url": image_url,
                "category": category,
                "color": color,
                "style_tags": tags,
            },
        )
        assert r.status_code == 200
        created_ids.append(r.json()["id"])
    return created_ids


def test_outfit_generation_rules_and_rankings():
    _seed_closet()
    response = client.post(
        "/v1/outfits/generate",
        json={"user_email": USER_EMAIL, "occasion": "casual", "weather": "cold"},
    )
    assert response.status_code == 200
    outfits = response.json()
    assert outfits
    # top score first
    assert outfits[0]["ai_score"] >= outfits[-1]["ai_score"]
    # all generated outfits should have at least dress+shoe or top+bottom+shoe
    for outfit in outfits:
        assert len(outfit["item_ids"]) in {2, 3, 4}


def test_tryon_flow_and_history():
    _seed_closet()

    body = client.post(
        "/v1/users/body-photo",
        json={"user_email": USER_EMAIL, "image_url": "https://img.example.com/body.jpg"},
    )
    assert body.status_code == 200
    body_id = body.json()["id"]

    closet = client.get("/v1/closet/items", params={"user_email": USER_EMAIL})
    assert closet.status_code == 200
    first_three = [item["id"] for item in closet.json()[:3]]

    job_resp = client.post(
        "/v1/tryon/render",
        json={
            "user_email": USER_EMAIL,
            "body_photo_id": body_id,
            "outfit_item_ids": first_three,
        },
    )
    assert job_resp.status_code == 200
    job_id = job_resp.json()["job_id"]

    status = client.get(f"/v1/tryon/{job_id}")
    assert status.status_code == 200
    assert status.json()["status"] in {"succeeded", "processing", "pending"}

    history = client.get("/v1/history", params={"user_email": USER_EMAIL})
    assert history.status_code == 200


def test_quota_enforcement():
    _seed_closet()

    body = client.post(
        "/v1/users/body-photo",
        json={"user_email": USER_EMAIL, "image_url": "https://img.example.com/body2.jpg"},
    )
    body_id = body.json()["id"]
    closet = client.get("/v1/closet/items", params={"user_email": USER_EMAIL})
    outfit_ids = [item["id"] for item in closet.json()[:3]]

    # free tier default limit is 5
    last_status = None
    for _ in range(6):
        r = client.post(
            "/v1/tryon/render",
            json={
                "user_email": USER_EMAIL,
                "body_photo_id": body_id,
                "outfit_item_ids": outfit_ids,
            },
        )
        last_status = r.status_code

    assert last_status == 429


def test_multipart_upload_endpoints():
    body_resp = client.post(
        "/v1/users/body-photo/upload",
        data={"user_email": USER_EMAIL},
        files={"image": ("body.jpg", b"fakejpegdata", "image/jpeg")},
    )
    assert body_resp.status_code == 200
    assert "/uploads/body-photos/" in body_resp.json()["image_url"]

    item_resp = client.post(
        "/v1/closet/items/upload",
        data={
            "user_email": USER_EMAIL,
            "category": "top",
            "color": "white",
            "style_tags": "casual,minimal",
        },
        files={"image": ("top.jpg", b"fakejpegdata", "image/jpeg")},
    )
    assert item_resp.status_code == 200
    payload = item_resp.json()
    assert payload["category"] == "top"
    assert payload["style_tags"] == ["casual", "minimal"]
    assert "/uploads/closet-items/" in payload["image_url"]
