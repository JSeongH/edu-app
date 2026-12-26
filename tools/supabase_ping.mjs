// Supabase 무료 프로젝트가 활동 부족으로 멈추지 않게 데이터베이스를 가볍게 조회한다(.github/workflows/supabase-ping.yml이 매일 실행).
// 주소와 공개 키는 배포된 사이트의 스크립트에서 읽는다. 저장소와 GitHub에 키를 따로 두지 않는다.
// 로그인하지 않은 조회라 RLS가 빈 목록을 돌려준다. 개인 기록은 읽지도 바꾸지도 않는다.
//   node tools/supabase_ping.mjs
const SITE = process.env.SITE_URL || 'https://edu-app.pages.dev';
const get = (url, init) => fetch(url, { signal: AbortSignal.timeout(20_000), ...init });

async function text(path) {
	const r = await get(new URL(path, SITE));
	if (!r.ok) throw new Error(`${path}: HTTP ${r.status}`);
	return r.text();
}

// 서비스 워커의 미리 저장 목록에 사이트 스크립트가 모두 들어 있다. 로그인 코드(sync)부터 본다.
async function findSupabase() {
	const files = [...new Set((await text('/sw.js')).match(/_astro\/[\w.-]+\.js/g) ?? [])].sort((a, b) => b.includes('sync') - a.includes('sync'));
	for (const f of files) {
		const js = await text(`/${f}`);
		const url = js.match(/https:\/\/[a-z0-9]{20}\.supabase\.co/)?.[0];
		const key = js.match(/sb_publishable_[\w-]+/)?.[0];
		if (url && key) return { url, key };
	}
	throw new Error('배포된 사이트에서 Supabase 주소와 공개 키를 찾지 못했다');
}

async function query(url, key, table) {
	for (let i = 1; ; i++) {
		try {
			const r = await get(`${url}/rest/v1/${table}?select=*&limit=1`, { headers: { apikey: key } });
			if (!r.ok) throw new Error(`HTTP ${r.status}`);
			const rows = await r.json();
			if (rows.length) throw new Error('로그인하지 않았는데 기록이 보인다. RLS 정책을 확인한다');
			return;
		} catch (e) {
			if (i === 3) throw new Error(`${table} 조회 실패: ${e.message}${e.cause ? ` (${e.cause.code ?? e.cause.message})` : ''}`);
			await new Promise((ok) => setTimeout(ok, 10_000));
		}
	}
}

try {
	const { url, key } = await findSupabase();
	for (const table of ['attempts', 'progress']) await query(url, key, table);
	console.log('Supabase 데이터베이스가 정상으로 응답했다');
} catch (e) {
	console.error(`${e.message}\n대시보드에서 프로젝트가 멈췄는지(Paused) 확인하고 멈췄으면 복원한다: https://supabase.com/dashboard`);
	process.exitCode = 1;
}
