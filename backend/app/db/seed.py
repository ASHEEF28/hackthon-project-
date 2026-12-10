from typing import Any, Dict


def get_initial_demo_data() -> Dict[str, Any]:
    """Return initial demo profiles, reports, matches, and notifications."""
    profiles = [
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "name": "Aarav Owner",
            "email": "owner@khojai.demo",
            "role": "user",
            "created_at": "2026-12-10T08:00:00Z",
        },
        {
            "id": "22222222-2222-2222-2222-222222222222",
            "name": "Meera Finder",
            "email": "finder@khojai.demo",
            "role": "user",
            "created_at": "2026-12-10T08:00:00Z",
        },
        {
            "id": "33333333-3333-3333-3333-333333333333",
            "name": "Security Admin",
            "email": "admin@khojai.demo",
            "role": "admin",
            "created_at": "2026-12-10T08:00:00Z",
        },
    ]

    reports = [
        {
            "id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
            "user_id": "11111111-1111-1111-1111-111111111111",
            "type": "lost",
            "category": "backpack",
            "colour": "navy blue",
            "brand": "Wildcraft",
            "ocr_text": "CSE 2026",
            "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"],
            "description": "Navy Wildcraft backpack with red keychain, last seen near cafeteria.",
            "image_url": "/demo/lost-backpack.svg",
            "zone": "Cafeteria",
            "lat": 17.4400,
            "lng": 78.3500,
            "event_time": "2026-12-10T13:30:00Z",
            "private_details": {
                "inner_zip_item": "USB drive",
                "sticker": "CSE 2026",
                "keychain": "red Hot Wheels car",
            },
            "status": "matched",
            "gemini_analysis": {
                "category": "backpack",
                "colour": "navy blue",
                "brand": "Wildcraft",
                "ocr_text": "CSE 2026",
                "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"],
                "confidence": 0.91,
            },
            "created_at": "2026-12-10T13:35:00Z",
        },
        {
            "id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
            "user_id": "22222222-2222-2222-2222-222222222222",
            "type": "found",
            "category": "backpack",
            "colour": "navy blue",
            "brand": "Wildcraft",
            "ocr_text": "CSE 2026",
            "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"],
            "description": "Found navy Wildcraft backpack near Library 2F.",
            "image_url": "/demo/found-backpack.svg",
            "zone": "Library 2F",
            "lat": 17.4420,
            "lng": 78.3520,
            "event_time": "2026-12-10T14:10:00Z",
            "private_details": {
                "inner_zip_item": "USB drive",
                "sticker": "CSE 2026",
                "keychain": "red Hot Wheels car",
            },
            "status": "matched",
            "gemini_analysis": {
                "category": "backpack",
                "colour": "navy blue",
                "brand": "Wildcraft",
                "ocr_text": "CSE 2026",
                "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"],
                "confidence": 0.94,
            },
            "created_at": "2026-12-10T14:12:00Z",
        },
        {
            "id": "cccccccc-cccc-cccc-cccc-cccccccccccc",
            "user_id": "22222222-2222-2222-2222-222222222222",
            "type": "found",
            "category": "earbuds",
            "colour": "white",
            "brand": "Apple",
            "ocr_text": "AIRPODS PRO",
            "distinctive_features": ["scratched charging case", "blue silicone sleeve"],
            "description": "Found white wireless earbuds case outside Auditorium Gate B.",
            "image_url": "/demo/found-earbuds.svg",
            "zone": "Auditorium Gate B",
            "lat": 17.4412,
            "lng": 78.3488,
            "event_time": "2026-12-10T11:15:00Z",
            "private_details": {
                "engraving": "M.K. 07",
                "case_sticker": "minimalist wave",
                "left_bud_mark": "tiny nick",
            },
            "status": "open",
            "gemini_analysis": {
                "category": "earbuds",
                "colour": "white",
                "brand": "Apple",
                "ocr_text": "AIRPODS PRO",
                "distinctive_features": ["scratched charging case", "blue silicone sleeve"],
                "confidence": 0.89,
            },
            "created_at": "2026-12-10T11:20:00Z",
        },
        {
            "id": "dddddddd-dddd-dddd-dddd-dddddddddddd",
            "user_id": "22222222-2222-2222-2222-222222222222",
            "type": "found",
            "category": "water bottle",
            "colour": "matte black",
            "brand": "Hydro Flask",
            "ocr_text": "HACK 2026",
            "distinctive_features": ["dented base", "carabiner clip"],
            "description": "Found matte black insulated bottle left on Innovation Lab bench.",
            "image_url": "/demo/found-bottle.svg",
            "zone": "Innovation Lab",
            "lat": 17.4392,
            "lng": 78.3514,
            "event_time": "2026-12-10T09:45:00Z",
            "private_details": {
                "cap_note": "purple rubber ring",
                "bottom_sticker": "robot mascot",
                "contents": "empty",
            },
            "status": "open",
            "gemini_analysis": {
                "category": "water bottle",
                "colour": "matte black",
                "brand": "Hydro Flask",
                "ocr_text": "HACK 2026",
                "distinctive_features": ["dented base", "carabiner clip"],
                "confidence": 0.88,
            },
            "created_at": "2026-12-10T09:50:00Z",
        },
    ]

    matches = [
        {
            "id": "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
            "lost_report_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
            "found_report_id": "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb",
            "score": 91.4,
            "breakdown": {
                "image": 91.0,
                "text": 88.5,
                "location": 79.5,
                "time": 100.0,
                "features": 100.0,
                "category_brand": 100.0,
            },
            "explanation": (
                "Both reports describe a navy Wildcraft backpack with a red keychain and CSE 2026 text. "
                "The found item was logged 40 minutes after the loss near Library 2F, making the location and time highly plausible."
            ),
            "status": "pending",
            "created_at": "2026-12-10T14:15:00Z",
        }
    ]

    notifications = [
        {
            "id": "ffffffff-ffff-ffff-ffff-ffffffffffff",
            "user_id": "11111111-1111-1111-1111-111111111111",
            "match_id": "eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee",
            "title": "91.4% Strong Match Found for Your Backpack",
            "body": "Matchmaker Agent linked your Cafeteria report with a found Wildcraft backpack at Library 2F.",
            "read": False,
            "created_at": "2026-12-10T14:15:05Z",
        }
    ]

    return {
        "profiles": profiles,
        "reports": reports,
        "matches": matches,
        "notifications": notifications,
    }
