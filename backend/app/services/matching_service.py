import re
from datetime import datetime, timezone
from difflib import SequenceMatcher
from math import atan2, cos, radians, sin, sqrt
from typing import Any, Dict, List, Optional, Union

CATEGORY_GROUPS = [
    {"backpack", "bag", "rucksack", "knapsack", "satchel", "tote", "duffel", "suitcase"},
    {"earbuds", "airpods", "headphones", "headset", "earphones", "buds"},
    {"phone", "iphone", "smartphone", "mobile", "android", "pixel"},
    {"laptop", "macbook", "notebook", "ultrabook", "chromebook"},
    {"water bottle", "bottle", "flask", "thermos", "tumbler"},
    {"wallet", "purse", "cardholder", "clutch"},
    {"keys", "keychain", "key", "fob"},
    {"watch", "smartwatch", "fitness band"},
    {"glasses", "sunglasses", "spectacles", "eyewear"},
    {"charger", "powerbank", "adapter", "cable"},
    {"id card", "badge", "student id", "campus card", "passport"},
    {"jacket", "hoodie", "coat", "sweater"},
]


def _canonical_category(raw: str) -> str:
    cleaned = (raw or "").strip().lower()
    if not cleaned:
        return ""
    for group in CATEGORY_GROUPS:
        if cleaned in group or any(term in cleaned for term in group):
            return sorted(group)[0]
    return cleaned


def parse_event_time(value: Union[datetime, str]) -> datetime:
    if isinstance(value, datetime):
        dt = value
    else:
        raw = str(value).strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def text_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    seq_ratio = SequenceMatcher(None, a.lower(), b.lower()).ratio()
    tokens_a = {t for t in re.findall(r"[a-z0-9]+", a.lower()) if len(t) > 1}
    tokens_b = {t for t in re.findall(r"[a-z0-9]+", b.lower()) if len(t) > 1}
    if not tokens_a or not tokens_b:
        return seq_ratio
    jaccard = len(tokens_a.intersection(tokens_b)) / len(tokens_a.union(tokens_b))
    # Weighted blend rewards real word matches even when phrasing/order differs
    return max(seq_ratio, 0.4 * seq_ratio + 0.6 * jaccard)


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    radius = 6371000
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)

    x = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng / 2) ** 2
    y = 2 * atan2(sqrt(x), sqrt(1 - x))

    return radius * y


def location_score(lost: Dict[str, Any], found: Dict[str, Any]) -> float:
    if not all([lost.get("lat"), lost.get("lng"), found.get("lat"), found.get("lng")]):
        return 0.5

    distance = haversine_distance_m(
        float(lost["lat"]),
        float(lost["lng"]),
        float(found["lat"]),
        float(found["lng"]),
    )

    return max(0.0, 1 - distance / 1500)


def time_score(lost_time: Union[datetime, str], found_time: Union[datetime, str]) -> float:
    lost_dt = parse_event_time(lost_time)
    found_dt = parse_event_time(found_time)

    diff_hours = (found_dt - lost_dt).total_seconds() / 3600

    if diff_hours < -2:
        return 0.0

    if 0 <= diff_hours <= 48:
        return 1.0

    if 48 < diff_hours <= 168:
        return max(0.0, 1 - ((diff_hours - 48) / 120))

    return 0.0


def feature_overlap(a: List[str], b: List[str]) -> float:
    set_a = {x.strip().lower() for x in a if x}
    set_b = {x.strip().lower() for x in b if x}

    if not set_a or not set_b:
        return 0.0

    exact = len(set_a.intersection(set_b)) / len(set_a.union(set_b))
    if exact > 0:
        return exact

    # Soft token match across phrases (e.g. "red keychain" vs "red car keychain")
    tokens_a = {t for phrase in set_a for t in re.findall(r"[a-z0-9]+", phrase) if len(t) > 2}
    tokens_b = {t for phrase in set_b for t in re.findall(r"[a-z0-9]+", phrase) if len(t) > 2}
    if not tokens_a or not tokens_b:
        return 0.0
    return round(len(tokens_a.intersection(tokens_b)) / len(tokens_a.union(tokens_b)), 4)


def category_brand_match(lost: Dict[str, Any], found: Dict[str, Any]) -> float:
    lost_cat = (lost.get("category") or "").strip().lower()
    found_cat = (found.get("category") or "").strip().lower()
    same_category = lost_cat == found_cat or (
        bool(lost_cat) and _canonical_category(lost_cat) == _canonical_category(found_cat)
    )

    lost_brand = (lost.get("brand") or "").strip().lower()
    found_brand = (found.get("brand") or "").strip().lower()

    if same_category and lost_brand and found_brand and lost_brand == found_brand:
        return 1.0

    if same_category:
        return 0.5

    return 0.0


def visual_attribute_similarity(lost: Dict[str, Any], found: Dict[str, Any]) -> float:
    """Evaluate real visual compatibility from colour, brand/category, OCR, and distinctive visual traits."""
    lost_colour = (lost.get("colour") or "").strip().lower()
    found_colour = (found.get("colour") or "").strip().lower()
    if lost_colour and found_colour:
        if lost_colour == found_colour or lost_colour in found_colour or found_colour in lost_colour:
            colour_sim = 1.0
        else:
            colour_sim = 0.0
    else:
        colour_sim = 0.5

    cat_brand = category_brand_match(lost, found)
    feats = feature_overlap(
        lost.get("distinctive_features") or [],
        found.get("distinctive_features") or [],
    )

    lost_ocr = (lost.get("ocr_text") or "").strip().lower()
    found_ocr = (found.get("ocr_text") or "").strip().lower()
    if lost_ocr and found_ocr:
        ocr_sim = text_similarity(lost_ocr, found_ocr)
    else:
        ocr_sim = 0.5 if cat_brand >= 0.5 else 0.0

    return round(0.35 * colour_sim + 0.30 * cat_brand + 0.25 * feats + 0.10 * ocr_sim, 4)


def build_text(report: Dict[str, Any]) -> str:
    features = ", ".join(report.get("distinctive_features") or [])

    return " ".join(
        [
            report.get("category") or "",
            report.get("colour") or "",
            report.get("brand") or "",
            report.get("ocr_text") or "",
            report.get("description") or "",
            features,
        ]
    ).strip()


def label_for_score(score: float) -> str:
    if score >= 85:
        return "Strong match"
    if score >= 70:
        return "Possible match"
    if score >= 50:
        return "Weak match"
    return "No match"


def filter_candidate_reports(
    target_report: Dict[str, Any],
    candidates: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Pre-filter opposite-type open/matched reports (supporting category synonyms) before scoring."""
    target_cat = (target_report.get("category") or "").strip().lower()
    target_canon = _canonical_category(target_cat)
    filtered = []
    for candidate in candidates:
        if candidate.get("id") == target_report.get("id"):
            continue
        if candidate.get("status") in ("returned", "closed"):
            continue
        cand_cat = (candidate.get("category") or "").strip().lower()
        cand_canon = _canonical_category(cand_cat)
        if target_cat and cand_cat and target_canon != cand_canon:
            if target_cat not in cand_cat and cand_cat not in target_cat:
                continue
        filtered.append(candidate)
    return filtered


def score_match(
    lost: Dict[str, Any],
    found: Dict[str, Any],
    visual_override: Optional[float] = None,
) -> Dict[str, Any]:
    text_sim = text_similarity(build_text(lost), build_text(found))
    loc = location_score(lost, found)
    time = time_score(lost["event_time"], found["event_time"])
    features = feature_overlap(
        lost.get("distinctive_features") or [],
        found.get("distinctive_features") or [],
    )
    category_brand = category_brand_match(lost, found)

    if visual_override is not None:
        image_sim = max(0.0, min(1.0, float(visual_override)))
    elif lost.get("image_url") and found.get("image_url"):
        image_sim = visual_attribute_similarity(lost, found)
    else:
        image_sim = text_sim

    score = (
        0.35 * image_sim
        + 0.25 * text_sim
        + 0.15 * loc
        + 0.10 * time
        + 0.10 * features
        + 0.05 * category_brand
    )

    return {
        "score": round(score * 100, 2),
        "label": label_for_score(score * 100),
        "breakdown": {
            "image": round(image_sim * 100, 2),
            "text": round(text_sim * 100, 2),
            "location": round(loc * 100, 2),
            "time": round(time * 100, 2),
            "features": round(features * 100, 2),
            "category_brand": round(category_brand * 100, 2),
        },
    }
