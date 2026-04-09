import os


class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./wardrobe.db")
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local").lower()
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "./uploads")
    PUBLIC_UPLOAD_BASE_URL: str = os.getenv("PUBLIC_UPLOAD_BASE_URL", "http://127.0.0.1:8000/uploads")

    # S3 settings (used when STORAGE_BACKEND=s3)
    S3_BUCKET: str | None = os.getenv("S3_BUCKET")
    S3_REGION: str = os.getenv("S3_REGION", "us-east-1")
    S3_PREFIX: str = os.getenv("S3_PREFIX", "wardrobe")
    S3_PUBLIC_BASE_URL: str | None = os.getenv("S3_PUBLIC_BASE_URL")


settings = Settings()
