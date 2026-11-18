-- 과목 여러 개의 기록 키 허용(J3)과 사용자별 진도 행 상한. 0003 다음에 Supabase 대시보드 → SQL Editor에서 한 번 실행한다.
-- 다시 실행해도 안전하게 drop ... if exists / create or replace를 쓴다. 확인은 supabase/tests/0004_subject_keys_check.sql.
--
-- 키 규칙(사이트 site/src/lib/subject.ts와 같다):
--   AI 과목(처음부터 있던 과목)은 접두 없이 그대로: 진도 ch04, 풀이 ch04-i01. 이미 저장된 행은 모두 이 형식이고 그대로 통과한다.
--   다른 과목은 "<과목>:" 접두: 진도 js:ch06, 풀이 js:ch06-i01. 과목 이름은 영문 소문자로 시작하고 소문자·숫자·_·-로 16자까지.
--   "ai:" 접두는 받지 않는다. 같은 AI 기록이 두 형식(ch04, ai:ch04)으로 갈라져 저장되지 않게 한다.
--
-- 제약 이름: 0001이 열 옆에 이름 없이 단 check라 PostgreSQL이 붙인 기본 이름(<표>_<열>_check)이다.
-- 같은 이름으로 지우고 다시 만든다. 다른 이름의 형식 검사가 남아 있으면(기본 이름이 다르게 붙은 경우) 아무것도 바꾸지 않고 멈춘다.

begin;

do $$
declare
	extra text;
begin
	select string_agg(conname, ', ') into extra from pg_constraint
	where contype = 'c'
		and ((conrelid = 'public.attempts'::regclass and conname <> 'attempts_question_id_check' and pg_get_constraintdef(oid) like '%question_id%~%')
			or (conrelid = 'public.progress'::regclass and conname <> 'progress_page_id_check' and pg_get_constraintdef(oid) like '%page_id%~%'));
	if extra is not null then
		raise exception '0004 중단: 예상하지 못한 형식 검사 제약이 있다(%). 이름을 확인하고 이 파일을 고친 뒤 다시 실행한다.', extra;
	end if;
end;
$$;

-- 1. 형식 검사를 과목 접두 허용으로 넓힌다. 기존 행(접두 없음)은 새 검사도 통과하므로 not valid 없이 전체를 검사한다.
alter table public.attempts drop constraint if exists attempts_question_id_check;
alter table public.attempts add constraint attempts_question_id_check
	check (question_id ~ '^(?!ai:)([a-z][a-z0-9_-]{0,15}:)?ch[0-9]{2}-[ie][0-9]{2}$');

alter table public.progress drop constraint if exists progress_page_id_check;
alter table public.progress add constraint progress_page_id_check
	check (page_id ~ '^(?!ai:)([a-z][a-z0-9_-]{0,15}:)?ch[0-9]{2}$');

-- 2. 사용자별 진도 행 상한 400개.
-- 0002는 "page_id 형식 검사(ch00~ch99)로 사용자당 최대 100행"이라 진도 개수 제한을 두지 않았다. 과목 접두를 허용하면
-- 과목 이름이 사실상 무한이라 그 근거가 사라지므로, 0003(풀이 전체 상한)과 같은 문장 단위 트리거로 상한을 둔다.
-- 400의 근거: 과목은 AI(20장)·JS와 첫 화면에 예고한 수학·SQL·C·Django·HTML까지 7개 안팎이고 과목당 장은 20~30개라
-- 정상 이용은 200행 남짓이다. 그 두 배를 여유로 둔다. 진도 행은 100바이트 안팎이라 400행이어도 사용자당 약 40KB다.
-- after insert 문장 트리거: upsert(insert ... on conflict do update)에서 이미 있는 행을 고치는 경우는 inserted에 들어가지 않아
-- 세지도 막지도 않는다(상한에 닿은 뒤에도 완료 표시·위치 갱신은 된다). 새 행이 상한을 넘기면 그 문장 전체가 되돌아간다.
-- 동시 쓰기는 0002·0003과 같은 사용자별 잠금으로 줄을 세운다.
create or replace function public.progress_total_limit()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
	u uuid;
begin
	for u in select distinct user_id from inserted loop
		perform pg_advisory_xact_lock(hashtextextended(u::text, 0));
		if (select count(*) from public.progress where user_id = u) > 400 then
			raise exception 'progress total limit exceeded' using errcode = 'P0001', hint = '이 계정의 진도 기록이 400개를 넘었다.';
		end if;
	end loop;
	return null;
end;
$$;

drop trigger if exists progress_total_limit on public.progress;
create trigger progress_total_limit after insert on public.progress
	referencing new table as inserted
	for each statement execute function public.progress_total_limit();

-- 풀이(attempts) 한도는 바꾸지 않는다: 하루 1,000개(0002)와 계정 전체 50,000개(0003)는 과목과 관계없이 사용자 단위로 센다.

commit;

-- 롤백(옛 제약 복원). 필요할 때만 아래 주석을 풀어 실행한다.
-- 주의: 과목 접두가 붙은 행(js:ch06 등)이 이미 하나라도 저장돼 있으면 add constraint가 그 행 때문에 실패하고
-- 트랜잭션 전체가 되돌아간다(아무것도 바뀌지 않는다). 그 행을 먼저 옮기거나 지울지는 따로 정해야 한다.
-- 접두 행이 있는지 먼저 확인: select count(*) from public.attempts where question_id like '%:%';
--                             select count(*) from public.progress where page_id like '%:%';
--
-- begin;
-- drop trigger if exists progress_total_limit on public.progress;
-- drop function if exists public.progress_total_limit();
-- alter table public.attempts drop constraint if exists attempts_question_id_check;
-- alter table public.attempts add constraint attempts_question_id_check check (question_id ~ '^ch[0-9]{2}-[ie][0-9]{2}$');
-- alter table public.progress drop constraint if exists progress_page_id_check;
-- alter table public.progress add constraint progress_page_id_check check (page_id ~ '^ch[0-9]{2}$');
-- commit;
