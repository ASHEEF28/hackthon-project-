create extension if not exists "uuid-ossp";

create table if not exists profiles (
  id uuid primary key,
  name text not null,
  email text unique not null,
  role text not null default 'user' check (role in ('user', 'admin')),
  created_at timestamptz default now()
);

create table if not exists reports (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid references profiles(id) on delete cascade,
  type text not null check (type in ('lost', 'found')),
  category text not null,
  colour text,
  brand text,
  ocr_text text,
  distinctive_features jsonb default '[]'::jsonb,
  description text,
  image_url text,
  zone text not null,
  lat double precision,
  lng double precision,
  event_time timestamptz not null,
  private_details jsonb default '{}'::jsonb,
  status text not null default 'open' check (status in ('open', 'matched', 'verified', 'returned', 'closed')),
  gemini_analysis jsonb default '{}'::jsonb,
  created_at timestamptz default now()
);

create table if not exists matches (
  id uuid primary key default uuid_generate_v4(),
  lost_report_id uuid references reports(id) on delete cascade,
  found_report_id uuid references reports(id) on delete cascade,
  score numeric not null,
  breakdown jsonb not null,
  explanation text,
  status text not null default 'pending' check (status in ('pending', 'claimed', 'verified', 'rejected', 'returned')),
  created_at timestamptz default now()
);

create table if not exists verifications (
  id uuid primary key default uuid_generate_v4(),
  match_id uuid references matches(id) on delete cascade,
  questions jsonb not null,
  answers jsonb default '[]'::jsonb,
  score integer default 0,
  passed boolean default false,
  attempts integer default 0,
  created_at timestamptz default now()
);

create table if not exists handovers (
  id uuid primary key default uuid_generate_v4(),
  match_id uuid references matches(id) on delete cascade,
  token_hash text not null,
  desk text not null,
  expires_at timestamptz not null,
  scanned_at timestamptz,
  scanned_by uuid references profiles(id),
  created_at timestamptz default now()
);

create table if not exists notifications (
  id uuid primary key default uuid_generate_v4(),
  user_id uuid references profiles(id) on delete cascade,
  match_id uuid references matches(id) on delete cascade,
  title text not null,
  body text not null,
  read boolean default false,
  created_at timestamptz default now()
);

create index if not exists idx_reports_type_status on reports(type, status);
create index if not exists idx_reports_location on reports(lat, lng);
create index if not exists idx_matches_lost on matches(lost_report_id);
create index if not exists idx_matches_found on matches(found_report_id);

-- Row Level Security policies for Supabase
alter table profiles enable row level security;
alter table reports enable row level security;
alter table matches enable row level security;
alter table verifications enable row level security;
alter table handovers enable row level security;
alter table notifications enable row level security;
