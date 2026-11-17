-- 사용자별 풀이 기록 전체 상한(DB 용량 남용 방지). 0002 다음에 Supabase 대시보드 → SQL Editor에서 한 번 실행한다.
-- 다시 실행해도 안전하게 create or replace / drop ... if exists를 쓴다. 확인은 supabase/tests/0003_total_limit_check.sql.
-- 0002의 하루 1,000개 제한만으로는 계정 하나가 오래 쓰거나 계정을 여러 개 만들면 무료 DB(500MB)를 채울 수 있다.
-- 상한 50,000개: 문항 258개를 매일 200문항씩 풀어도 8개월이 넘는 양이다. 행 하나 약 300~400바이트라 사용자당 약 20MB.

-- 문장마다 한 번만 센다(행마다 세면 100개 묶음 하나에 전체 개수를 100번 센다).
-- 새로 들어간 행(transition table)의 사용자마다 잠그고 센다. 동시 쓰기는 0002와 같은 사용자별 잠금으로 줄을 세운다.
create or replace function public.attempts_total_limit()
returns trigger
language plpgsql
set search_path = ''
as $$
declare
	u uuid;
begin
	for u in select distinct user_id from inserted loop
		perform pg_advisory_xact_lock(hashtextextended(u::text, 0));
		if (select count(*) from public.attempts where user_id = u) > 50000 then
			raise exception 'attempts total limit exceeded' using errcode = 'P0001', hint = '이 계정의 풀이 기록이 50,000개를 넘었다.';
		end if;
	end loop;
	return null;
end;
$$;

drop trigger if exists attempts_total_limit on public.attempts;
create trigger attempts_total_limit after insert on public.attempts
	referencing new table as inserted
	for each statement execute function public.attempts_total_limit();
