import math
import re
from typing import Any, Dict, List


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def report_to_search_doc(report: Dict[str, Any]) -> str:
    return " ".join(
        [
            str(report.get("type") or ""),
            str(report.get("category") or ""),
            str(report.get("colour") or ""),
            str(report.get("brand") or ""),
            str(report.get("ocr_text") or ""),
            str(report.get("description") or ""),
            str(report.get("zone") or ""),
            " ".join(report.get("distinctive_features") or []),
        ]
    ).strip()


def fallback_extract(description: str, has_image: bool = False) -> Dict[str, Any]:
    text = (description or "").strip()
    lower = text.lower()

    category_map = {
        "backpack": ["backpack", "bag", "rucksack", "knapsack", "satchel", "tote"],
        "laptop": ["laptop", "macbook", "thinkpad", "notebook", "chromebook"],
        "phone": ["phone", "iphone", "pixel", "samsung", "galaxy", "oneplus", "mobile", "smartphone"],
        "wallet": ["wallet", "purse", "cardholder", "clutch"],
        "earbuds": ["earbuds", "airpods", "headphones", "headset", "earphones", "buds"],
        "water bottle": ["bottle", "flask", "thermos", "tumbler"],
        "keys": ["keys", "keychain", "car key", "key"],
        "id card": ["id card", "badge", "student id", "campus card", "passport"],
        "watch": ["watch", "smartwatch", "fitbit", "garmin"],
        "glasses": ["glasses", "sunglasses", "spectacles", "ray-ban"],
        "charger": ["charger", "powerbank", "power bank", "adapter", "usb-c"],
        "jacket": ["jacket", "hoodie", "coat", "blazer", "sweater"],
        "umbrella": ["umbrella"],
    }
    detected_category = "personal item"
    for cat, keywords in category_map.items():
        if any(kw in lower for kw in keywords):
            detected_category = cat
            break

    colours = [
        "navy blue",
        "matte black",
        "midnight blue",
        "space grey",
        "space gray",
        "rose gold",
        "dark green",
        "light blue",
        "black",
        "blue",
        "red",
        "green",
        "silver",
        "white",
        "grey",
        "gray",
        "brown",
        "yellow",
        "orange",
        "purple",
        "pink",
        "gold",
    ]
    detected_colour = next((c for c in colours if c in lower), None)

    brands = [
        "Wildcraft",
        "Apple",
        "Dell",
        "HP",
        "Lenovo",
        "Samsung",
        "OnePlus",
        "Google",
        "Sony",
        "JBL",
        "Bose",
        "Boat",
        "Hydro Flask",
        "Nike",
        "Puma",
        "Adidas",
        "Jansport",
        "Fossil",
        "Casio",
        "Ray-Ban",
        "Anker",
    ]
    detected_brand = next((b for b in brands if b.lower() in lower), None)

    ocr_match = re.search(r"\b([A-Z]{2,10}[\s-]?\d{2,4})\b", text)
    ocr_text = ocr_match.group(1) if ocr_match else None

    feature_candidates = [
        "red keychain",
        "torn left strap",
        "front zipper pocket",
        "scratched charging case",
        "scratched case",
        "blue silicone sleeve",
        "dented base",
        "carabiner clip",
        "cracked screen",
        "carbon skin",
        "corner dent",
        "leather strap",
        "zipper tag",
        "metallic clasp",
    ]
    found_features = [feat for feat in feature_candidates if feat in lower]
    if not found_features and text:
        words = [w.strip(".,!?") for w in text.split() if len(w.strip(".,!?")) > 3]
        stop = {"with", "near", "found", "lost", "left", "this", "that", "from", "have", "about", "inside"}
        keywords = [w for w in words if w.lower() not in stop and w.lower() != detected_category]
        if keywords:
            found_features = [f for f in [" ".join(keywords[:2]), " ".join(keywords[2:4])] if f][:2]
    if not found_features and has_image and not text:
        found_features = ["uploaded photo trait"]

    return {
        "category": detected_category,
        "colour": detected_colour,
        "brand": detected_brand,
        "ocr_text": ocr_text,
        "distinctive_features": found_features,
        "confidence": 0.91 if found_features or detected_brand else 0.78,
        "cached": False,
        "source": "gemini-demo-fallback",
    }


def fallback_questions(hidden_details: Dict[str, Any], item_context: Dict[str, Any]) -> List[Dict[str, str]]:
    prompt_templates = {
        "inner_zip_item": "What item was inside the inner zip or compartment?",
        "sticker": "What sticker, wallpaper, or custom text was on the item?",
        "keychain": "What keychain, accessory, or secret detail was attached?",
        "engraving": "What engraving or personal marking is on the item?",
        "case_sticker": "What sticker or design is on the case?",
        "left_bud_mark": "What small mark is visible on the left piece?",
        "cap_note": "What detail distinguishes the cap or top section?",
        "bottom_sticker": "What sticker is placed on the bottom?",
        "contents": "What was inside when it was lost?",
    }

    questions: List[Dict[str, str]] = []
    for key, val in hidden_details.items():
        if len(questions) >= 3:
            break
        if val is None or str(val).strip() == "":
            continue
        question_text = prompt_templates.get(
            key,
            f"What specific detail did you record for '{key.replace('_', ' ')}'?",
        )
        questions.append({"question": question_text, "expected_answer": str(val).strip()})

    fallback_pool = [
        {
            "question": "What exact brand or model appears on the item?",
            "expected_answer": str(item_context.get("brand") or item_context.get("category") or "unknown"),
        },
        {
            "question": "What visible text, engraving, or tag is on the item?",
            "expected_answer": str(item_context.get("ocr_text") or item_context.get("colour") or "none"),
        },
        {
            "question": "Which campus location or zone was it last seen at?",
            "expected_answer": str(item_context.get("zone") or "campus"),
        },
    ]
    for fallback_q in fallback_pool:
        if len(questions) >= 3:
            break
        if all(q["question"] != fallback_q["question"] for q in questions):
            questions.append(fallback_q)

    return questions[:3]


def fallback_clues(category: str) -> Dict[str, Any]:
    cat_lower = (category or "").lower()
    presets = {
        "earbuds": {
            "inner_zip_item": "custom engraving or serial suffix",
            "sticker": "inner lid sticker or scuff location",
            "keychain": "paired Bluetooth device name",
            "tips": [
                "Record exact Bluetooth pairing name (e.g. 'Aarav AirPods').",
                "Note tiny scratches inside the charging case lid.",
            ],
        },
        "water bottle": {
            "inner_zip_item": "seal ring colour inside cap",
            "sticker": "bottom sticker or dent side",
            "keychain": "carabiner colour or strap mark",
            "tips": [
                "Note any stickers on the underside.",
                "Record what markings are inside the cap.",
            ],
        },
    }
    chosen = presets.get(
        cat_lower,
        {
            "inner_zip_item": "item inside inner pocket (e.g. USB drive, notebook)",
            "sticker": "unique sticker or handwritten name tag",
            "keychain": "exact keychain or hidden tag detail",
            "tips": [
                "Avoid clues visible in the main thumbnail.",
                "Prefer contents inside pockets, engravings, or serial tags.",
            ],
        },
    )
    return {**chosen, "source": "gemini-demo-fallback"}


def fallback_chat(
    message: str,
    safe_reports: List[Dict[str, Any]],
    safe_matches: List[Dict[str, Any]],
) -> Dict[str, Any]:
    q = message.lower()
    tokens = [tok for tok in re.findall(r"[a-z0-9]+", q) if len(tok) > 2]
    matched_items = [r for r in safe_reports if any(tok in report_to_search_doc(r).lower() for tok in tokens)]
    if matched_items:
        top = matched_items[0]
        reply = (
            f"I found a {top.get('type')} {top.get('colour') or ''} {top.get('brand') or ''} "
            f"{top.get('category')} near {top.get('zone')} (status: {top.get('status')}). "
            "Next step: inspect the AI Match Detail or run Ownership Guardian verification to unlock a one-time QR pickup pass."
        ).replace("  ", " ")
    elif safe_matches:
        m = safe_matches[0]
        reply = (
            f"There is an active {round(float(m.get('score', 0)), 1)}% match ({m.get('status')}): "
            f"{m.get('explanation')} Open Match Detail to verify ownership."
        )
    else:
        reply = (
            f"KhojAI is tracking {len(safe_reports)} public reports. "
            "Submit a lost or found item with a photo so Gemini Vision Detective can extract Item DNA and search for matches."
        )
    return {"reply": reply, "source": "gemini-demo-fallback", "live": False}
