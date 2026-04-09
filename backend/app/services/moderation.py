from urllib.parse import urlparse


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
SUPPORTED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_UPLOAD_BYTES = 8 * 1024 * 1024


def validate_image_url(image_url: str) -> bool:
    parsed = urlparse(image_url)
    if parsed.scheme not in {"http", "https"}:
        return False
    lower = image_url.lower()
    return any(lower.endswith(ext) for ext in SUPPORTED_IMAGE_EXTENSIONS)


def is_safe_content(image_url: str) -> bool:
    blocked_terms = {"nsfw", "weapon", "violence"}
    lower = image_url.lower()
    return not any(term in lower for term in blocked_terms)


def validate_upload(content_type: str | None, content: bytes, filename: str | None) -> bool:
    if content_type not in SUPPORTED_IMAGE_CONTENT_TYPES:
        return False
    if len(content) == 0 or len(content) > MAX_UPLOAD_BYTES:
        return False
    if filename:
        lower = filename.lower()
        if not any(lower.endswith(ext) for ext in SUPPORTED_IMAGE_EXTENSIONS):
            return False
    return True
