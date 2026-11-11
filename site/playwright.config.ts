import { defineConfig } from '@playwright/test';

// 빌드 결과(dist)를 미리보기 서버로 띄워 검사한다. 먼저 npm run build.
export default defineConfig({
	testDir: 'tests/e2e',
	timeout: 90_000,
	fullyParallel: true,
	reporter: [['list']],
	use: { baseURL: 'http://127.0.0.1:4321', locale: 'ko-KR' },
	webServer: {
		command: 'npx astro preview --port 4321 --host 127.0.0.1',
		url: 'http://127.0.0.1:4321/',
		reuseExistingServer: true,
		timeout: 60_000,
	},
});
