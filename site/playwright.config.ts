import { defineConfig } from '@playwright/test';

// 빌드 결과(dist)를 미리보기 서버로 띄워 검사한다. 먼저 npm run build.
// Port comes from EDU_PORT (default 4321), same value as scripts/check.mjs.
const port = process.env.EDU_PORT || '4321';

export default defineConfig({
	testDir: 'tests/e2e',
	timeout: 90_000,
	fullyParallel: true,
	reporter: [['list']],
	use: { baseURL: `http://localhost:${port}`, locale: 'ko-KR' },
	webServer: {
		command: `npx astro preview --port ${port}`,
		url: `http://localhost:${port}/`,
		reuseExistingServer: true,
		timeout: 60_000,
	},
});
