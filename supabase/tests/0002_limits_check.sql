-- 0002_limits.sql 확인용. 0002를 실행한 뒤 Supabase 대시보드 → SQL Editor에서 실행한다.
-- 트랜잭션 안에서 시험용 사용자를 만들어 그 사용자로 로그인한 것처럼(authenticated) 쓰고, 끝에 일부러 오류를 내서 모두 되돌린다.
-- 기대 결과: "ALL PASS (rolled back)" 오류 하나. 다른 문구가 나오면 그 항목이 실패한 것이다. 실제 계정의 기록은 건드리지 않는다.
do $$
declare
	uid uuid := gen_random_uuid();
	dup uuid := gen_random_uuid();
	got timestamptz;
	n int;
	failed boolean;
begin
	insert into auth.users (id, email, aud, role) values (uid, 'limits-check-' || uid || '@example.invalid', 'authenticated', 'authenticated');
	perform set_config('request.jwt.claims', json_build_object('sub', uid, 'role', 'authenticated')::text, true);
	perform set_config('role', 'authenticated', true);
	if current_user <> 'authenticated' or auth.uid() is distinct from uid then
		raise exception 'FAIL: 역할 전환 실패(current_user=%, auth.uid()=%)', current_user, auth.uid();
	end if;

	-- 1. 정상 크기 answer는 들어간다(한글 200자, 숫자, 참거짓).
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at) values
		(gen_random_uuid(), 'ch00-i01', 1, true, to_jsonb(repeat('가', 200)), now()),
		(gen_random_uuid(), 'ch00-i01', 1, true, '2'::jsonb, now()),
		(gen_random_uuid(), 'ch00-i01', 1, true, 'false'::jsonb, now());

	-- 2. 큰 answer, 객체 answer는 막힌다.
	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), 'ch00-i01', 1, true, to_jsonb(repeat('a', 2000)), now());
	exception when check_violation then failed := true;
	end;
	if not failed then raise exception 'FAIL: 2,000바이트 answer가 들어갔다'; end if;

	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), 'ch00-i01', 1, true, '{"a":1}'::jsonb, now());
	exception when check_violation then failed := true;
	end;
	if not failed then raise exception 'FAIL: 객체 answer가 들어갔다'; end if;

	-- 3. received_at은 클라이언트가 옛 시각을 넣어도 서버 시각이 된다.
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at, received_at)
	values (dup, 'ch00-i01', 1, true, '1'::jsonb, now(), '2000-01-01')
	returning received_at into got;
	if got < now() - interval '1 minute' then raise exception 'FAIL: received_at을 클라이언트가 정했다(%)', got; end if;

	-- 4. last_position 길이 제한.
	insert into public.progress (page_id, completed, last_position, updated_at) values ('ch00', false, repeat('a', 200), now());
	failed := false;
	begin
		update public.progress set last_position = repeat('a', 201) where user_id = uid and page_id = 'ch00';
	exception when check_violation then failed := true;
	end;
	if not failed then raise exception 'FAIL: 201자 last_position이 들어갔다'; end if;

	-- 5. 24시간 1,000개 제한. 지금 4개 → 996개를 더 넣어 1,000개를 채운다(통과해야 한다).
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
	select gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now() from generate_series(1, 996);
	select count(*) into n from public.attempts where user_id = uid;
	if n <> 1000 then raise exception 'FAIL: 1,000개를 채우지 못했다(%)', n; end if;

	-- 5-1. 1,001번째는 막힌다.
	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now());
	exception when raise_exception then failed := true;
	end;
	if not failed then raise exception 'FAIL: 1,001번째 풀이가 들어갔다'; end if;

	-- 5-2. 한도에서도 이미 있는 id 재전송(클라이언트 upsert ignoreDuplicates와 같은 문)은 막히지 않는다.
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
	values (dup, 'ch00-i01', 1, true, '1'::jsonb, now())
	on conflict (id) do nothing;

	-- 5-3. 새 행과 중복이 섞인 묶음은 묶음 전체가 되돌아간다(클라이언트는 그 묶음을 대기열에 남긴다).
	failed := false;
	begin
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at)
		values (dup, 'ch00-i01', 1, true, '1'::jsonb, now()), (gen_random_uuid(), 'ch00-i01', 1, true, '1'::jsonb, now())
		on conflict (id) do nothing;
	exception when raise_exception then failed := true;
	end;
	if not failed then raise exception 'FAIL: 한도를 넘는 묶음이 들어갔다'; end if;
	select count(*) into n from public.attempts where user_id = uid;
	if n <> 1000 then raise exception 'FAIL: 막힌 묶음 뒤 행 수가 %', n; end if;

	raise exception 'ALL PASS (rolled back)';
end;
$$;
