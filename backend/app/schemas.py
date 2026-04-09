from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from .models import GarmentCategory, JobStatus


class UserCreate(BaseModel):
    email: EmailStr


class UserOut(BaseModel):
    id: int
    email: EmailStr


class BodyPhotoInput(BaseModel):
    user_email: EmailStr
    image_url: str


class BodyPhotoOut(BaseModel):
    id: int
    image_url: str
    created_at: datetime


class ClosetItemInput(BaseModel):
    user_email: EmailStr
    image_url: str
    category: GarmentCategory
    color: str | None = None
    style_tags: list[str] = Field(default_factory=list)


class ClosetItemOut(BaseModel):
    id: int
    image_url: str
    category: GarmentCategory
    color: str | None
    style_tags: list[str]


class OutfitGenerateRequest(BaseModel):
    user_email: EmailStr
    occasion: str | None = None
    weather: str | None = None


class OutfitCandidateOut(BaseModel):
    item_ids: list[int]
    ai_score: float


class TryOnRenderRequest(BaseModel):
    user_email: EmailStr
    body_photo_id: int
    outfit_item_ids: list[int]


class TryOnJobStatusOut(BaseModel):
    job_id: int
    status: JobStatus
    eta_seconds: int | None = None
    result_image_url: str | None = None
    error_code: str | None = None


class HistoryItemOut(BaseModel):
    job_id: int
    result_image_url: str
    created_at: datetime


class SubscriptionCheckoutRequest(BaseModel):
    user_email: EmailStr
    tier: str = "pro"


class APIMessage(BaseModel):
    message: str
