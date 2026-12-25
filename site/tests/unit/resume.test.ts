// 이어 읽기가 어느 장, 어느 절로 가는지.
import { describe, expect, it } from 'vitest';
import { sectionAt } from '../../src/lib/reading';
import { resumeFrom } from '../../src/lib/resume';

const subjects = [{ id: 'ai', chapters: ['ch00', 'ch01', 'ch02'] }, { id: 'c', chapters: ['ch00', 'ch01'] }];
const row = (pageId: string, completed: boolean, lastPosition: string | null = null) => ({ pageId, completed, lastPosition, updatedAt: '2026-12-26T00:00:00Z' });

describe('이어 읽기', () => {
	it('안 끝난 장은 읽던 절로', () => {
		expect(resumeFrom('/ai/ch01/', [row('ch01', false, '1-2-배열')], subjects)).toMatchObject({ kind: 'reading', href: `/ai/ch01/#${encodeURIComponent('1-2-배열')}` });
		expect(resumeFrom('/ai/ch01/', [row('ch01', false)], subjects)?.href).toBe('/ai/ch01/');
	});
	it('끝난 장이면 다음 장. 이미 읽던 장이면 그 절로', () => {
		expect(resumeFrom('/c/ch00/', [row('c:ch00', true, 'x')], subjects)).toMatchObject({ kind: 'next', from: 'ch00', href: '/c/ch01/' });
		expect(resumeFrom('/c/ch00/', [row('c:ch00', true), row('c:ch01', false, 'y')], subjects)).toMatchObject({ kind: 'reading', href: '/c/ch01/#y' });
	});
	it('뒤가 다 끝났으면 앞의 안 끝난 장, 모두 끝났으면 마침', () => {
		expect(resumeFrom('/ai/ch02/', [row('ch02', true), row('ch00', true)], subjects)).toMatchObject({ chapter: 'ch01' });
		expect(resumeFrom('/c/ch01/', [row('c:ch00', true), row('c:ch01', true)], subjects)).toMatchObject({ kind: 'finished', href: '/review/' });
	});
	it('없는 장이거나 기록이 없으면 null', () => {
		expect(resumeFrom('/ai/ch99/', [], subjects)).toBeNull();
		expect(resumeFrom(undefined, [], subjects)).toBeNull();
	});
	it('지금 읽는 절은 선을 지난 마지막 제목', () => {
		const h = [{ id: 'a', top: -500 }, { id: 'b', top: 90 }, { id: 'c', top: 400 }];
		expect(sectionAt(h, 120)).toBe('b');
		expect(sectionAt(h, -600)).toBeNull();
	});
});
