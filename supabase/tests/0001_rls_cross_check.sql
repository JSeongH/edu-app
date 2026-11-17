-- 0001_records.sql의 행 수준 보안(RLS) 교차 확인: 다른 사람의 기록을 읽기·고치기·지우기·대신 쓰기를 할 수 없는가.
-- Supabase 대시보드 → SQL Editor에서 실행한다. 트랜잭션 안에서 시험용 사용자 A·B를 만들고, 끝에 일부러 오류를 내서 모두 되돌린다.
-- 기대 결과: "ALL PASS (rolled back)" 오류 하나. 다른 문구가 나오면 그 항목이 실패한 것이다. 실제 계정의 기록은 건드리지 않는다.
do $$
declare
	a uuid := gen_random_uuid();
	b uuid := gen_random_uuid();
	att uuid := gen_random_uuid();
	n int;
	failed boolean;
begin
	insert into auth.users (id, email, aud, role) values
		(a, 'rls-a-' || a || '@example.invalid', 'authenticated', 'authenticated'),
		(b, 'rls-b-' || b || '@example.invalid', 'authenticated', 'authenticated');

	-- A로 로그인한 것처럼 A의 풀이·진도를 하나씩 넣는다.
	perform set_config('request.jwt.claims', json_build_object('sub', a, 'role', 'authenticated')::text, true);
	perform set_config('role', 'authenticated', true);
	if current_user <> 'authenticated' or auth.uid() is distinct from a then
		raise exception 'FAIL: A로 역할 전환 실패(current_user=%, auth.uid()=%)', current_user, auth.uid();
	end if;
	insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at) values (att, 'ch00-i01', 1, true, '1'::jsonb, now());
	insert into public.progress (page_id, completed, updated_at) values ('ch00', true, now());
	select count(*) into n from public.attempts where user_id = a;
	if n <> 1 then raise exception 'FAIL: A가 자기 풀이를 못 본다(%)', n; end if;

	-- B로 바꾼다.
	perform set_config('request.jwt.claims', json_build_object('sub', b, 'role', 'authenticated')::text, true);
	if auth.uid() is distinct from b then raise exception 'FAIL: B로 전환 실패'; end if;

	-- 1. B는 A의 기록을 읽지 못한다.
	select count(*) into n from public.attempts where user_id = a;
	if n <> 0 then raise exception 'FAIL: B가 A의 풀이 %개를 읽었다', n; end if;
	select count(*) into n from public.progress where user_id = a;
	if n <> 0 then raise exception 'FAIL: B가 A의 진도 %개를 읽었다', n; end if;

	-- 2. B는 A의 진도를 고치지 못한다(조건에 맞는 행이 안 보여 0행 수정).
	update public.progress set completed = false where user_id = a;
	get diagnostics n = row_count;
	if n <> 0 then raise exception 'FAIL: B가 A의 진도 %행을 고쳤다', n; end if;

	-- 3. B는 A의 풀이를 고치거나 지우지 못한다(attempts에는 수정·삭제 정책이 없다).
	update public.attempts set correct = false where id = att;
	get diagnostics n = row_count;
	if n <> 0 then raise exception 'FAIL: B가 A의 풀이를 고쳤다'; end if;
	delete from public.attempts where id = att;
	get diagnostics n = row_count;
	if n <> 0 then raise exception 'FAIL: B가 A의 풀이를 지웠다'; end if;
	delete from public.progress where user_id = a;
	get diagnostics n = row_count;
	if n <> 0 then raise exception 'FAIL: B가 A의 진도를 지웠다'; end if;

	-- 4. B는 A 이름으로 기록을 넣지 못한다(with check 위반).
	failed := false;
	begin
		insert into public.attempts (id, user_id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), a, 'ch00-i01', 1, false, '0'::jsonb, now());
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: B가 A 이름으로 풀이를 넣었다'; end if;
	failed := false;
	begin
		insert into public.progress (user_id, page_id, completed, updated_at) values (a, 'ch01', true, now());
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: B가 A 이름으로 진도를 넣었다'; end if;

	-- 5. B는 자기 진도의 주인을 A로 바꾸지 못한다(수정 정책의 with check).
	insert into public.progress (page_id, completed, updated_at) values ('ch02', false, now());
	failed := false;
	begin
		update public.progress set user_id = a where user_id = b and page_id = 'ch02';
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: B가 자기 진도를 A 것으로 바꿨다'; end if;

	-- 6. 로그인하지 않은 요청(anon)은 아무 기록도 읽지 못하고 쓰지 못한다.
	perform set_config('request.jwt.claims', json_build_object('role', 'anon')::text, true);
	perform set_config('role', 'anon', true);
	failed := false;
	begin
		select count(*) into n from public.attempts;
		failed := n = 0; -- 권한이 있어도 정책이 없어 0행이어야 한다
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: anon이 풀이 %개를 읽었다', n; end if;
	failed := false;
	begin
		insert into public.attempts (id, user_id, question_id, question_rev, correct, answer, answered_at)
		values (gen_random_uuid(), a, 'ch00-i01', 1, true, '1'::jsonb, now());
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: anon이 풀이를 넣었다'; end if;
	failed := false;
	begin
		select count(*) into n from public.progress;
		failed := n = 0;
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: anon이 진도 %개를 읽었다', n; end if;
	failed := false;
	begin
		insert into public.progress (user_id, page_id, completed, updated_at) values (a, 'ch03', true, now());
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: anon이 진도를 넣었다'; end if;
	failed := false;
	begin
		update public.progress set completed = false where user_id = a;
		get diagnostics n = row_count;
		failed := n = 0;
	exception when insufficient_privilege then failed := true;
	end;
	if not failed then raise exception 'FAIL: anon이 진도 %행을 고쳤다', n; end if;

	raise exception 'ALL PASS (rolled back)';
end;
$$;
