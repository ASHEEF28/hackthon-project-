insert into profiles (id, name, email, role) values
('11111111-1111-1111-1111-111111111111', 'Aarav Owner', 'owner@khojai.demo', 'user'),
('22222222-2222-2222-2222-222222222222', 'Meera Finder', 'finder@khojai.demo', 'user'),
('33333333-3333-3333-3333-333333333333', 'Security Admin', 'admin@khojai.demo', 'admin')
on conflict (id) do nothing;

insert into reports (
  id, user_id, type, category, colour, brand, ocr_text,
  distinctive_features, description, zone, lat, lng, event_time,
  private_details, status, gemini_analysis
) values
(
  'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
  '11111111-1111-1111-1111-111111111111',
  'lost',
  'backpack',
  'navy blue',
  'Wildcraft',
  'CSE 2026',
  '["red keychain", "torn left strap", "front zipper pocket"]'::jsonb,
  'Navy Wildcraft backpack with red keychain, last seen near cafeteria.',
  'Cafeteria',
  17.4400,
  78.3500,
  '2026-12-10T13:30:00Z',
  '{"inner_zip_item": "USB drive", "sticker": "CSE 2026", "keychain": "red Hot Wheels car"}'::jsonb,
  'matched',
  '{"category": "backpack", "colour": "navy blue", "brand": "Wildcraft", "ocr_text": "CSE 2026", "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"], "confidence": 0.91}'::jsonb
),
(
  'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
  '22222222-2222-2222-2222-222222222222',
  'found',
  'backpack',
  'navy blue',
  'Wildcraft',
  'CSE 2026',
  '["red keychain", "torn left strap", "front zipper pocket"]'::jsonb,
  'Found navy Wildcraft backpack near Library 2F.',
  'Library 2F',
  17.4420,
  78.3520,
  '2026-12-10T14:10:00Z',
  '{"inner_zip_item": "USB drive", "sticker": "CSE 2026", "keychain": "red Hot Wheels car"}'::jsonb,
  'matched',
  '{"category": "backpack", "colour": "navy blue", "brand": "Wildcraft", "ocr_text": "CSE 2026", "distinctive_features": ["red keychain", "torn left strap", "front zipper pocket"], "confidence": 0.94}'::jsonb
),
(
  'cccccccc-cccc-cccc-cccc-cccccccccccc',
  '22222222-2222-2222-2222-222222222222',
  'found',
  'earbuds',
  'white',
  'Apple',
  'AIRPODS PRO',
  '["scratched charging case", "blue silicone sleeve"]'::jsonb,
  'Found white wireless earbuds case outside Auditorium Gate B.',
  'Auditorium Gate B',
  17.4412,
  78.3488,
  '2026-12-10T11:15:00Z',
  '{"engraving": "M.K. 07", "case_sticker": "minimalist wave", "left_bud_mark": "tiny nick"}'::jsonb,
  'open',
  '{"category": "earbuds", "colour": "white", "brand": "Apple", "ocr_text": "AIRPODS PRO", "distinctive_features": ["scratched charging case", "blue silicone sleeve"], "confidence": 0.89}'::jsonb
),
(
  'dddddddd-dddd-dddd-dddd-dddddddddddd',
  '22222222-2222-2222-2222-222222222222',
  'found',
  'water bottle',
  'matte black',
  'Hydro Flask',
  'HACK 2026',
  '["dented base", "carabiner clip"]'::jsonb,
  'Found matte black insulated bottle left on Innovation Lab bench.',
  'Innovation Lab',
  17.4392,
  78.3514,
  '2026-12-10T09:45:00Z',
  '{"cap_note": "purple rubber ring", "bottom_sticker": "robot mascot", "contents": "empty"}'::jsonb,
  'open',
  '{"category": "water bottle", "colour": "matte black", "brand": "Hydro Flask", "ocr_text": "HACK 2026", "distinctive_features": ["dented base", "carabiner clip"], "confidence": 0.88}'::jsonb
)
on conflict (id) do nothing;

insert into matches (
  id, lost_report_id, found_report_id, score, breakdown, explanation, status
) values
(
  'eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee',
  'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
  'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
  91.4,
  '{"image": 91.0, "text": 88.5, "location": 80.1, "time": 100.0, "features": 100.0, "category_brand": 100.0}'::jsonb,
  'Both reports describe a navy Wildcraft backpack with a red keychain and CSE 2026 text. The found item was logged 40 minutes after the loss and only 306m away, making the location and time highly plausible.',
  'pending'
)
on conflict (id) do nothing;
