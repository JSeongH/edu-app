-- 0004_subject_keys.sql 확인용. 0004를 실행한 뒤 Supabase 대시보드 → SQL Editor에서 실행한다.
-- 트랜잭션 안에서 시험용 사용자를 만들어 그 사용자로 로그인한 것처럼(authenticated) 쓰고, 끝에 일부러 오류를 내서 모두 되돌린다.
-- 기대 결과: "ALL PASS (rolled back)" 오류 하나. 다른 문구가 나오면 그 항목이 실패한 것이다. 실제 계정의 기록은 건드리지 않는다.
do $$
declare
	uid uuid := gen_random_uuid();
	k text;
	n int;
	failed boolean;
begin
	insert into auth.users (id, email, aud, role) values (uid, 'keys-check-' || uid || '@example.invalid', 'authenticated', 'authenticated');
	perform set_config('request.jwt.claims', json_build_object('sub', uid, 'role', 'authenticated')::text, true);
	perform set_config('role', 'authenticated', true);
	if current_user <> 'authenticated' or auth.uid() is distinct from uid then
		raise exception 'FAIL: 역할 전환 실패(current_user=%, auth.uid()=%)', current_user, auth.uid();
	end if;

	-- 1. 들어가야 하는 키: AI(접두 없음, 기존 형식)와 다른 과목(접두). 과목 이름 16자까지, 숫자·_·- 포함.
	foreach k in array array['ch00-i01', 'ch19-e12', 'js:ch06-i01', 'js:ch00-e01', 'sql_2-x:ch10-i99', 'abcdefghijklmnop:ch01-i01'] loop
		insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at) values (gen_random_uuid(), k, 1, true, '1'::jsonb, now());
	end loop;
	foreach k in array array['ch00', 'ch19', 'js:ch06', 'sql_2-x:ch10', 'abcdefghijklmnop:ch01'] loop
		insert into public.progress (page_id, completed, updated_at) values (k, false, now());
	end loop;

	-- 2. 막혀야 하는 키: 대문자, 콜론 두 개, 접두만, 빈 접두, 숫자로 시작하는 과목, 17자 과목, ai: 접두, 장 형식 위반.
	foreach k in array array['JS:ch06-i01', 'Js:ch06-i01', 'js:CH06-i01', 'js::ch06-i01', 'a:b:ch06-i01', 'js:', 'js:ch06', ':ch06-i01',
			'1js:ch06-i01', 'abcdefghijklmnopq:ch01-i01', 'ai:ch04-i01', 'js:ch6-i01', 'js:ch06-x01', 'js:ch06-i01 ', 'js ch06-i01'] loop
		failed := false;
		begin
			insert into public.attempts (id, question_id, question_rev, correct, answer, answered_at) values (gen_random_uuid(), k, 1, true, '1'::jsonb, now());
		exception when check_violation then failed := true;
		end;
		if not failed then raise exception 'FAIL: 풀이 키 %가 들어갔다', k; end if;
	end loop;
	foreach k in array array['JS:ch06', 'js:CH06', 'js::ch06', 'a:b:ch06', 'js:', ':ch06', '1js:ch06', 'abcdefghijklmnopq:ch01', 'ai:ch04',
			'js:ch06-i01', 'js:ch6', 'ch100', 'js:ch06 '] loop
		failed := false;
		begin
			insert into public.progress (page_id, completed, updated_at) values (k, false, now());
		exception when check_violation then failed := true;
		end;
		if not failed then raise exception 'FAIL: 진도 키 %가 들어갔다', k; end if;
	end loop;

	-- 3. 진도 행 상한 400개. 지금 5행 → 395행을 더 넣어 400행을 채운다(통과해야 한다).
	insert into public.progress (page_id, completed, updated_at)
	select format('t%s:ch%s', i / 100, lpad((i % 100)::text, 2, '0')), false, now() from generate_series(0, 394) as i;
	select count(*) into n from public.progress where user_id = uid;
	if n <> 400 then raise exception 'FAIL: 진도 400행을 채우지 못했다(%)', n; end if;

	-- 3-1. 401번째는 막힌다(상한 트리거의 오류여야 한다).
	failed := false;
	begin
		insert into public.progress (page_id, completed, updated_at) values ('t9:ch00', false, now());
	exception when raise_exception then failed := sqlerrm = 'progress total limit exceeded';
	end;
	if not failed then raise exception 'FAIL: 401번째 진도가 들어갔거나 다른 오류로 막혔다'; end if;

	-- 3-2. 상한에서도 이미 있는 행의 갱신(클라이언트 upsert와 같은 문)은 된다.
	insert into public.progress (page_id, completed, updated_at) values ('js:ch06', true, now())
	on conflict (user_id, page_id) do update set completed = excluded.completed, updated_at = excluded.updated_at;
	select count(*) into n from public.progress where user_id = uid and page_id = 'js:ch06' and completed;
	if n <> 1 then raise exception 'FAIL: 상한에서 기존 진도를 고치지 못했다'; end if;

	-- 3-3. 기존 행 갱신과 새 행이 섞인 묶음은 묶음 전체가 되돌아간다(클라이언트는 그 오류를 상태 줄에 보인다).
	failed := false;
	begin
		insert into public.progress (page_id, completed, updated_at) values ('ch00', true, now()), ('t9:ch01', false, now())
		on conflict (user_id, page_id) do update set completed = excluded.completed, updated_at = excluded.updated_at;
	exception when raise_exception then failed := sqlerrm = 'progress total limit exceeded';
	end;
	if not failed then raise exception 'FAIL: 상한을 넘는 진도 묶음이 들어갔다'; end if;
	select count(*) into n from public.progress where user_id = uid and page_id = 'ch00' and completed;
	if n <> 0 then raise exception 'FAIL: 막힌 묶음의 갱신이 남았다'; end if;

	raise exception 'ALL PASS (rolled back)';
end;
$$;
