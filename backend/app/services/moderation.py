from urllib.parse import urlparse


SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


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
