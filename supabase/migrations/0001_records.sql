-- 학습 기록 테이블과 권한(docs/01_설계.md 8절). Supabase 대시보드 → SQL Editor에서 한 번 실행한다.
-- 다시 실행해도 안전하게 if not exists / drop policy if exists를 쓴다.

-- 풀이 기록: 추가와 조회만. 풀이 id는 클라이언트가 만든 uuid라서 같은 풀이를 두 번 올려도 한 번만 들어간다.
create table if not exists public.attempts (
	id uuid primary key,
	user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
	question_id text not null check (question_id ~ '^ch[0-9]{2}-[ie][0-9]{2}$'),
	question_rev integer not null check (question_rev > 0),
	correct boolean not null,
	answer jsonb,
	answered_at timestamptz not null,
	received_at timestamptz not null default now()
);
create index if not exists attempts_user_idx on public.attempts (user_id, answered_at);

-- 진도: 장마다 한 행. 완료는 OR, 위치는 늦게 바뀐 쪽(병합은 클라이언트가 한다).
create table if not exists public.progress (
	user_id uuid not null default auth.uid() references auth.users (id) on delete cascade,
	page_id text not null check (page_id ~ '^ch[0-9]{2}$'),
	completed boolean not null default false,
	last_position text,
	updated_at timestamptz not null,
	primary key (user_id, page_id)
);

alter table public.attempts enable row level security;
alter table public.progress enable row level security;

-- 정책: 본인 행만. attempts는 update·delete 정책을 두지 않는다(=불가). progress는 delete 정책을 두지 않는다.
drop policy if exists "attempts: 본인 조회" on public.attempts;
drop policy if exists "attempts: 본인 추가" on public.attempts;
create policy "attempts: 본인 조회" on public.attempts for select to authenticated using ((select auth.uid()) = user_id);
create policy "attempts: 본인 추가" on public.attempts for insert to authenticated with check ((select auth.uid()) = user_id);

drop policy if exists "progress: 본인 조회" on public.progress;
drop policy if exists "progress: 본인 추가" on public.progress;
drop policy if exists "progress: 본인 수정" on public.progress;
create policy "progress: 본인 조회" on public.progress for select to authenticated using ((select auth.uid()) = user_id);
create policy "progress: 본인 추가" on public.progress for insert to authenticated with check ((select auth.uid()) = user_id);
create policy "progress: 본인 수정" on public.progress for update to authenticated
	using ((select auth.uid()) = user_id) with check ((select auth.uid()) = user_id);

-- 로그인하지 않은 요청(anon)은 아무것도 못 한다: 정책이 authenticated에만 있다.
