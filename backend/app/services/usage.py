from datetime import datetime

from sqlalchemy.orm import Session

from ..models import SubscriptionPlan, SubscriptionTier, UsageCounter


def get_or_create_subscription(db: Session, user_id: int) -> SubscriptionPlan:
    sub = db.query(SubscriptionPlan).filter(SubscriptionPlan.user_id == user_id).first()
    if sub:
        return sub
    sub = SubscriptionPlan(user_id=user_id, tier=SubscriptionTier.FREE, daily_tryon_limit=5)
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return sub


def check_and_increment_tryon_quota(db: Session, user_id: int) -> bool:
    subscription = get_or_create_subscription(db, user_id)
    day = datetime.utcnow().strftime("%Y-%m-%d")

    usage = (
        db.query(UsageCounter)
        .filter(UsageCounter.user_id == user_id, UsageCounter.day == day)
        .first()
    )
    if usage is None:
        usage = UsageCounter(user_id=user_id, day=day, tryon_count=0)
        db.add(usage)
        db.commit()
        db.refresh(usage)

    if usage.tryon_count >= subscription.daily_tryon_limit:
        return False

    usage.tryon_count += 1
    db.commit()
    return True
