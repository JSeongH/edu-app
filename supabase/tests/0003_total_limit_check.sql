-- 0003_total_limit.sql 확인용. 0003을 실행한 뒤 Supabase 대시보드 → SQL Editor에서 실행한다.
-- 트랜잭션 안에서 시험용 사용자를 만들고, 끝에 일부러 오류를 내서 모두 되돌린다. 실제 계정의 기록은 건드리지 않는다.
-- 기대 결과: "ALL PASS (rolled back)" 오류 하나. 다른 문구가 나오면 그 항목이 실패한 것이다.
-- 주의: 49,999행을 빠르게 넣으려고 시험 동안 attempts의 0002 트리거를 잠깐 끈다(되돌리면 원래대로 켜진다).
-- 그동안 몇 초 attempts 쓰기가 기다리므로 사이트 이용이 적은 때 실행한다.
-- 이 시험은 연결 하나에서 순서대로 넣는다. 두 기기가 동시에 경계를 넘는 경우(사용자별 잠금)는 연결 두 개가 필요해 여기서 시험하지 않는다.
do $$
declare
	uid uuid := gen_random_uuid();
	n int;
	failed boolean;
begin
	insert into auth.users (id, email, aud, role) values (uid, 'total-check-' || uid || '@example.invalid', 'authenticated', 'authenticated');

	-- 1. 49,999행을 미리 채운다(하루 제한·받은 시각 트리거는 잠깐 끈다. 전체 상한 트리거는 켜 둔다).
	alter table public.attempts disable trigger attempts_daily_limit;
	alter table public.attempts disable trigger attempts_received_now;
	insert into public.attempts (id, user_id, question_id, question_rev, correct, answer, answered_at, received_at)
	select gen_random_uuid(), uid, 'ch00-i01', 1, true, '1'::jsonb, now() - interval '2 days', now() - interval '2 days'
	from generate_series(1, 49999);
	alter table public.attempts enable trigger attempts_daily_limit;
	alter table public.attempts enable trigger attempts_received_now;

	-- 이 사용자로 로그인한 것처럼(authenticated) 쓴다.
	perform set_config('request.jwt.claims', json_build_object('sub', uid, 'role', 'authenticated')::text, true);
	perform set_config('role', 'authenticated', true);
	if current_user <> 'authenticated' or auth.uid() is distinct from uid then
		raise exception 'FAIL: 역할 전환 실패(current_user=%, auth.uid()=%)', current_user, auth.uid();
	end if;

	-- 2. 상한을 넘기는 묶음(새 행 2개 → 50,001개)은 묶음 전체가 되돌아간다(1개만 들어가고 멈추지 않는다).
	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now()), (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now());
	exception when raise_exception then
		failed := sqlerrm = 'attempts total limit exceeded';
	end;
	if not failed then raise exception 'FAIL: 상한을 넘기는 묶음이 들어갔거나 다른 오류로 막혔다'; end if;
	select count(*) into n from public.attempts where user_id = uid;
	if n <> 49999 then raise exception 'FAIL: 막힌 묶음 뒤 행 수가 %(49,999여야 한다)', n; end if;

	-- 2-1. 50,000번째는 들어간다.
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
	values (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now());
	select count(*) into n from public.attempts where user_id = uid;
	if n <> 50000 then raise exception 'FAIL: 50,000개를 채우지 못했다(%)', n; end if;

	-- 3. 50,001번째는 막힌다.
	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now());
	exception when raise_exception then
		failed := sqlerrm = 'attempts total limit exceeded';
	end;
	if not failed then raise exception 'FAIL: 50,001번째 풀이가 들어갔거나 다른 오류로 막혔다'; end if;

	-- 4. 상한에서도 이미 있는 id 재전송(on conflict do nothing)은 막히지 않는다(새 행이 없어 개수가 늘지 않는다).
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
	select id, question_id, question_rev, correct, answer, answered_at from public.attempts where user_id = uid limit 1
	on conflict (id) do nothing;

	raise exception 'ALL PASS (rolled back)';
end;
$$;
