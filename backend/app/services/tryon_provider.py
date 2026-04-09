import time
from dataclasses import dataclass


@dataclass
class TryOnProviderResult:
    status: str
    output_image: str
    provider_metadata: dict


class TryOnProvider:
    def render_tryon(self, body_photo: str, garment_images: list[str], options: dict) -> TryOnProviderResult:
        raise NotImplementedError


class MockHostedTryOnProvider(TryOnProvider):
    def render_tryon(self, body_photo: str, garment_images: list[str], options: dict) -> TryOnProviderResult:
        # Simulates external hosted API latency while keeping p95 under the 10s target.
        time.sleep(1.2)
        seed = abs(hash(body_photo + "-" + "-".join(garment_images))) % 100000
        return TryOnProviderResult(
            status="succeeded",
            output_image=f"https://cdn.tryon.app/generated/{seed}.png",
            provider_metadata={"provider": "mock-hosted", "quality": "mvp"},
        )
