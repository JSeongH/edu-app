/// <reference types="vite-plugin-pwa/client" />
declare const __BUILD_ID__: string;

interface ImportMetaEnv {
	readonly PUBLIC_SUPABASE_URL?: string;
	readonly PUBLIC_SUPABASE_PUBLISHABLE_KEY?: string;
}
