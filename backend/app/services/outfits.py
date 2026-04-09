from ..models import ClosetItem, GarmentCategory


def _tags(item: ClosetItem) -> set[str]:
    if not item.style_tags:
        return set()
    return {t.strip() for t in item.style_tags.split(",") if t.strip()}


def rule_based_candidates(items: list[ClosetItem]) -> list[list[ClosetItem]]:
    by_category: dict[GarmentCategory, list[ClosetItem]] = {}
    for item in items:
        by_category.setdefault(item.category, []).append(item)

    outfits: list[list[ClosetItem]] = []

    # top + bottom + footwear (+ optional outerwear)
    for top in by_category.get(GarmentCategory.TOP, []):
        for bottom in by_category.get(GarmentCategory.BOTTOM, []):
            for shoe in by_category.get(GarmentCategory.FOOTWEAR, []):
                outfits.append([top, bottom, shoe])
                for outer in by_category.get(GarmentCategory.OUTERWEAR, []):
                    outfits.append([top, bottom, shoe, outer])

    # dress + footwear (+ optional outerwear)
    for dress in by_category.get(GarmentCategory.DRESS, []):
        for shoe in by_category.get(GarmentCategory.FOOTWEAR, []):
            outfits.append([dress, shoe])
            for outer in by_category.get(GarmentCategory.OUTERWEAR, []):
                outfits.append([dress, shoe, outer])

    # dedupe by item ids
    deduped = {}
    for outfit in outfits:
        key = tuple(sorted(i.id for i in outfit))
        deduped[key] = outfit

    return list(deduped.values())


def ai_rank_score(outfit: list[ClosetItem], occasion: str | None = None, weather: str | None = None) -> float:
    score = 0.5

    colors = [c.color.lower() for c in outfit if c.color]
    if len(colors) == len(set(colors)):
        score += 0.1

    tags = [t for item in outfit for t in _tags(item)]
    if tags:
        score += min(0.25, len(set(tags)) * 0.03)

    if occasion:
        o = occasion.lower()
        if any(o in _tags(item) for item in outfit):
            score += 0.1

    if weather:
        w = weather.lower()
        has_outer = any(item.category == GarmentCategory.OUTERWEAR for item in outfit)
        if w in {"cold", "rainy"} and has_outer:
            score += 0.1
        if w == "hot" and not has_outer:
            score += 0.05

    return min(0.99, round(score, 3))


def top_ranked_outfits(items: list[ClosetItem], occasion: str | None, weather: str | None, limit: int = 12):
    candidates = rule_based_candidates(items)
    scored = [
        (candidate, ai_rank_score(candidate, occasion=occasion, weather=weather))
        for candidate in candidates
    ]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]
