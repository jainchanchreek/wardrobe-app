import uuid
from dataclasses import dataclass
from pathlib import Path

from ..settings import settings


@dataclass
class StoredObject:
    object_key: str
    public_url: str


class StorageBackend:
    def store_bytes(self, *, content: bytes, folder: str, filename: str) -> StoredObject:
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    def __init__(self, root_dir: str, public_base_url: str) -> None:
        self.root_dir = Path(root_dir)
        self.public_base_url = public_base_url.rstrip("/")
        self.root_dir.mkdir(parents=True, exist_ok=True)

    def store_bytes(self, *, content: bytes, folder: str, filename: str) -> StoredObject:
        safe_folder = folder.strip("/").replace("..", "")
        suffix = Path(filename).suffix.lower() or ".jpg"
        object_key = f"{safe_folder}/{uuid.uuid4().hex}{suffix}"

        target_path = self.root_dir / object_key
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(content)

        return StoredObject(object_key=object_key, public_url=f"{self.public_base_url}/{object_key}")


class S3StorageBackend(StorageBackend):
    def __init__(
        self,
        *,
        bucket: str,
        region: str,
        prefix: str,
        public_base_url: str | None = None,
    ) -> None:
        try:
            import boto3
        except ImportError as exc:
            raise RuntimeError("boto3 is required for S3 storage backend") from exc

        self._client = boto3.client("s3", region_name=region)
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.public_base_url = public_base_url.rstrip("/") if public_base_url else None
        self.region = region

    def store_bytes(self, *, content: bytes, folder: str, filename: str) -> StoredObject:
        suffix = Path(filename).suffix.lower() or ".jpg"
        folder = folder.strip("/").replace("..", "")
        object_key = f"{self.prefix}/{folder}/{uuid.uuid4().hex}{suffix}"
        self._client.put_object(
            Bucket=self.bucket,
            Key=object_key,
            Body=content,
            ContentType=_mime_from_suffix(suffix),
        )

        if self.public_base_url:
            public_url = f"{self.public_base_url}/{object_key}"
        else:
            public_url = f"https://{self.bucket}.s3.{self.region}.amazonaws.com/{object_key}"
        return StoredObject(object_key=object_key, public_url=public_url)


def _mime_from_suffix(suffix: str) -> str:
    mapping = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
    }
    return mapping.get(suffix, "application/octet-stream")


def get_storage_backend() -> StorageBackend:
    if settings.STORAGE_BACKEND == "s3":
        if not settings.S3_BUCKET:
            raise RuntimeError("S3_BUCKET must be set when STORAGE_BACKEND=s3")
        return S3StorageBackend(
            bucket=settings.S3_BUCKET,
            region=settings.S3_REGION,
            prefix=settings.S3_PREFIX,
            public_base_url=settings.S3_PUBLIC_BASE_URL,
        )

    # Cloud-ready knobs; local storage is default for MVP/dev.
    upload_dir = settings.UPLOAD_DIR
    public_base_url = settings.PUBLIC_UPLOAD_BASE_URL
    return LocalStorageBackend(root_dir=upload_dir, public_base_url=public_base_url)
