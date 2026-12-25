import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader, i18nLoader } from '@astrojs/starlight/loaders';
import { docsSchema, i18nSchema } from '@astrojs/starlight/schema';

// 장 원고(content/<과목>)의 프런트매터. sync-content가 그대로 옮긴다.
const chapterFields = z.object({
	chapter: z.number().int().optional(),
	order: z.number().int().optional(),
	minutes: z
		.object({ read: z.number(), practice: z.number(), setup: z.number().optional() })
		.optional(),
	prerequisites: z.array(z.number().int()).optional(),
	objectives: z
		// notebook은 ai(실습 노트북), exercise는 js 등(exercises/<과목>/chNN 실습 파일, count는 문제 수). 검사는 tools/check_quiz.py
		.array(z.object({ text: z.string(), check: z.enum(['quiz', 'notebook', 'exercise']), count: z.number().int().optional() }))
		.optional(),
});

export const collections = {
	docs: defineCollection({ loader: docsLoader(), schema: docsSchema({ extend: chapterFields }) }),
	// 화면 문구 중 Starlight에 한국어가 없는 것(검색창). src/content/i18n/ko.json
	i18n: defineCollection({ loader: i18nLoader(), schema: i18nSchema() }),
};
