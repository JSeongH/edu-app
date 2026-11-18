import { defineCollection } from 'astro:content';
import { z } from 'astro/zod';
import { docsLoader } from '@astrojs/starlight/loaders';
import { docsSchema } from '@astrojs/starlight/schema';

// 장 원고(content/<과목>)의 프런트매터. sync-content가 그대로 옮긴다.
const chapterFields = z.object({
	chapter: z.number().int().optional(),
	order: z.number().int().optional(),
	minutes: z
		.object({ read: z.number(), practice: z.number(), setup: z.number().optional() })
		.optional(),
	prerequisites: z.array(z.number().int()).optional(),
	objectives: z
		.array(z.object({ text: z.string(), check: z.enum(['quiz', 'notebook']) }))
		.optional(),
});

export const collections = {
	docs: defineCollection({ loader: docsLoader(), schema: docsSchema({ extend: chapterFields }) }),
};
