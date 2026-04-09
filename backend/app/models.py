from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, Enum as SqlEnum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class SubscriptionTier(str, Enum):
    FREE = "free"
    PRO = "pro"


class GarmentCategory(str, Enum):
    TOP = "top"
    BOTTOM = "bottom"
    OUTERWEAR = "outerwear"
    DRESS = "dress"
    FOOTWEAR = "footwear"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    body_photos: Mapped[list["BodyPhoto"]] = relationship(back_populates="user")
    closet_items: Mapped[list["ClosetItem"]] = relationship(back_populates="user")
    tryon_jobs: Mapped[list["TryOnJob"]] = relationship(back_populates="user")
    subscription: Mapped["SubscriptionPlan"] = relationship(back_populates="user", uselist=False)
    usage_counters: Mapped[list["UsageCounter"]] = relationship(back_populates="user")


class BodyPhoto(Base):
    __tablename__ = "body_photos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    image_url: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    user: Mapped[User] = relationship(back_populates="body_photos")


class ClosetItem(Base):
    __tablename__ = "closet_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    image_url: Mapped[str] = mapped_column(Text)
    category: Mapped[GarmentCategory] = mapped_column(SqlEnum(GarmentCategory), index=True)
    color: Mapped[str | None] = mapped_column(String(64), nullable=True)
    style_tags: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="closet_items")


class OutfitCandidate(Base):
    __tablename__ = "outfit_candidates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    item_ids_csv: Mapped[str] = mapped_column(Text)
    ai_score: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class TryOnJob(Base):
    __tablename__ = "tryon_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    body_photo_id: Mapped[int] = mapped_column(ForeignKey("body_photos.id"), index=True)
    outfit_item_ids_csv: Mapped[str] = mapped_column(Text)
    status: Mapped[JobStatus] = mapped_column(SqlEnum(JobStatus), default=JobStatus.PENDING, index=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped[User] = relationship(back_populates="tryon_jobs")
    result: Mapped["TryOnResult"] = relationship(back_populates="job", uselist=False)


class TryOnResult(Base):
    __tablename__ = "tryon_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    tryon_job_id: Mapped[int] = mapped_column(ForeignKey("tryon_jobs.id"), unique=True)
    result_image_url: Mapped[str] = mapped_column(Text)
    provider_metadata: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    job: Mapped[TryOnJob] = relationship(back_populates="result")


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    tier: Mapped[SubscriptionTier] = mapped_column(SqlEnum(SubscriptionTier), default=SubscriptionTier.FREE)
    daily_tryon_limit: Mapped[int] = mapped_column(Integer, default=5)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship(back_populates="subscription")


class UsageCounter(Base):
    __tablename__ = "usage_counters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    day: Mapped[str] = mapped_column(String(10), index=True)
    tryon_count: Mapped[int] = mapped_column(Integer, default=0)

    user: Mapped[User] = relationship(back_populates="usage_counters")
