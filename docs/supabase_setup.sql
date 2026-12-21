-- ============================================================
-- InterAct AI 高互動課堂系統 - Supabase 資料庫一鍵建置腳本
-- 使用方式：
-- 1. 登入 https://supabase.com 建立免費專案
-- 2. 左側選單點選「SQL Editor」→「New query」
-- 3. 貼上本檔案全部內容，按下右下角「Run」即可完成！
-- ============================================================

create table if not exists public.ia_sessions (
  room_code text primary key,
  title text not null default 'AI 高互動 InterAct 課堂',
  active_activity_id text,
  groups jsonb not null default '[]'::jsonb,
  danmaku_enabled boolean not null default true,
  timer jsonb not null default '{"running":false,"duration":300,"end_ts":0}'::jsonb,
  exit_ticket jsonb,
  camera_poll jsonb,
  picked_student jsonb,
  latest_transcript jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.ia_students (
  id text primary key,
  room_code text not null,
  name text not null,
  group_id text,
  points integer not null default 0,
  online boolean not null default true,
  last_seen timestamptz not null default now()
);

create table if not exists public.ia_activities (
  id text primary key,
  room_code text not null,
  type text not null,
  title text not null,
  prompt text default '',
  options jsonb not null default '[]'::jsonb,
  correct_index integer,
  image_data text,
  questions jsonb not null default '[]'::jsonb,
  status text not null default 'open',
  ai_analysis jsonb,
  created_at timestamptz not null default now()
);

create table if not exists public.ia_responses (
  id text primary key,
  room_code text not null,
  activity_id text not null,
  student_id text not null,
  student_name text not null,
  answer jsonb,
  text text default '',
  image_data text,
  points_data jsonb,
  score integer,
  total integer,
  ai_feedback text,
  created_at timestamptz not null default now()
);

create table if not exists public.ia_danmaku (
  id text primary key,
  room_code text not null,
  student_id text not null,
  student_name text not null,
  text text not null,
  created_at timestamptz not null default now()
);

create table if not exists public.ia_exit_responses (
  id text primary key,
  room_code text not null,
  student_id text not null,
  student_name text not null,
  rating integer not null default 5,
  reflection text default '',
  created_at timestamptz not null default now()
);

-- 啟用 RLS 並允許匿名課堂即時存取（使用 Publishable / Anon Key）
alter table public.ia_sessions enable row level security;
alter table public.ia_students enable row level security;
alter table public.ia_activities enable row level security;
alter table public.ia_responses enable row level security;
alter table public.ia_danmaku enable row level security;
alter table public.ia_exit_responses enable row level security;

drop policy if exists "ia_sessions_all" on public.ia_sessions;
create policy "ia_sessions_all" on public.ia_sessions for all using (true) with check (true);

drop policy if exists "ia_students_all" on public.ia_students;
create policy "ia_students_all" on public.ia_students for all using (true) with check (true);

drop policy if exists "ia_activities_all" on public.ia_activities;
create policy "ia_activities_all" on public.ia_activities for all using (true) with check (true);

drop policy if exists "ia_responses_all" on public.ia_responses;
create policy "ia_responses_all" on public.ia_responses for all using (true) with check (true);

drop policy if exists "ia_danmaku_all" on public.ia_danmaku;
create policy "ia_danmaku_all" on public.ia_danmaku for all using (true) with check (true);

drop policy if exists "ia_exit_responses_all" on public.ia_exit_responses;
create policy "ia_exit_responses_all" on public.ia_exit_responses for all using (true) with check (true);

-- 開啟 Realtime 即時推播（讓教師端與全班學生端零延遲同步）
do $$
begin
  alter publication supabase_realtime add table public.ia_sessions;
exception when duplicate_object then null;
end $$;
do $$
begin
  alter publication supabase_realtime add table public.ia_students;
exception when duplicate_object then null;
end $$;
do $$
begin
  alter publication supabase_realtime add table public.ia_activities;
exception when duplicate_object then null;
end $$;
do $$
begin
  alter publication supabase_realtime add table public.ia_responses;
exception when duplicate_object then null;
end $$;
do $$
begin
  alter publication supabase_realtime add table public.ia_danmaku;
exception when duplicate_object then null;
end $$;
do $$
begin
  alter publication supabase_realtime add table public.ia_exit_responses;
exception when duplicate_object then null;
end $$;

grant usage on schema public to anon, authenticated;
grant all on all tables in schema public to anon, authenticated;
notify pgrst, 'reload schema';
