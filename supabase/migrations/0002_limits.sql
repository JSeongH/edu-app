-- DB 남용 제한(SEC-02). 0001 다음에 Supabase 대시보드 → SQL Editor에서 한 번 실행한다.
-- 다시 실행해도 안전하게 drop ... if exists / create or replace를 쓴다. 확인은 supabase/tests/0002_limits_check.sql.
-- 가입은 열어 두므로, 로그인한 누구나 쓸 수 있는 크기와 개수를 여기서 막는다.

-- 1. 크기 제한
-- answer: 클라이언트는 숫자(객관식)·참거짓(OX)·문자열(빈칸, 입력 최대 200자, 보낼 때 900바이트 이하로 줄임)만 보낸다.
-- not valid: 이미 저장된 행은 검사하지 않는다(입력 제한 전의 긴 답 때문에 이 마이그레이션이 실패하지 않게). 새 행부터 검사한다.
alter table public.attempts drop constraint if exists attempts_answer_size;
alter table public.attempts add constraint attempts_answer_size check (
	answer is null
	or (jsonb_typeof(answer) in ('number', 'boolean', 'string') and octet_length(answer::text) <= 1000)
) not valid;

-- last_position: 절 앵커(id) 하나. 200자면 충분하다(지금 클라이언트는 쓰지 않아 모두 null).
alter table public.progress drop constraint if exists progress_last_position_size;
alter table public.progress add constraint progress_last_position_size check (
	last_position is null or char_length(last_position) <= 200
);

-- 2. 사용자별 풀이 기록 개수 제한: 최근 24시간에 받은 행이 1,000개를 넘으면 그 쓰기를 되돌린다.
-- 문항은 전체 258개다. 클라이언트는 100개씩 나눠 보내고 한도에 걸리면 남은 풀이를 대기열에 두었다가 나중에 보낸다(sync.ts).
-- progress는 (user_id, page_id) 기본키와 page_id 형식 검사로 사용자당 최대 100행이라 개수 제한을 두지 않는다.
create index if not exists attempts_user_received_idx on public.attempts (user_id, received_at);

-- received_at은 서버 시각으로 고정한다. 클라이언트가 옛 시각을 넣어 개수 세기를 피하지 못하게 한다.
create or replace function public.attempts_received_now()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
	new.received_at := now();
	return new;
end;
$$;

drop trigger if exists attempts_received_now on public.attempts;
create trigger attempts_received_now before insert on public.attempts
	for each row execute function public.attempts_received_now();

-- after insert: 실제로 들어간 행에만 돈다. 이미 있는 id를 다시 보내 on conflict do nothing으로 버려지는 행은 세지도 막지도 않는다
-- (응답만 잃고 재전송한 풀이가 한도 때문에 막히지 않게).
create or replace function public.attempts_daily_limit()
returns trigger
language plpgsql
set search_path = ''
as $$
begin
	-- 같은 사용자의 동시 쓰기가 서로의 행을 못 보고 함께 한도를 넘지 않게, 트랜잭션 동안 사용자별로 줄을 세운다.
	perform pg_advisory_xact_lock(hashtextextended(new.user_id::text, 0));
	if (
		select count(*) from public.attempts
		where user_id = new.user_id and received_at > now() - interval '24 hours'
	) > 1000 then
		raise exception 'attempts daily limit exceeded' using errcode = 'P0001', hint = '24시간 안에 받은 풀이가 1,000개를 넘었다.';
	end if;
	return null;
end;
$$;

drop trigger if exists attempts_daily_limit on public.attempts;
create trigger attempts_daily_limit after insert on public.attempts
	for each row execute function public.attempts_daily_limit();
