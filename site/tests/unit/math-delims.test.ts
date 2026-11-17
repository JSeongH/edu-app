// 한 줄 `$$식$$`(인라인으로 읽힘)을 원고 어디에 써도 찾는지(SEC-06-01)
import remarkGfm from 'remark-gfm';
import remarkMath from 'remark-math';
import remarkParse from 'remark-parse';
import { unified } from 'unified';
import { describe, expect, it } from 'vitest';
// @ts-expect-error 타입 선언 없는 빌드 스크립트 모듈
import { doubleDollarInline } from '../../scripts/math-delims.mjs';

const parser = unified().use(remarkParse).use(remarkGfm, { singleTilde: false }).use(remarkMath);
const lines = (md: string) => doubleDollarInline(parser.runSync(parser.parse(md)), md).map((n: any) => n.position.start.line);

describe('한 줄 $$식$$ 찾기', () => {
	it('문단·문장·목록·인용·표·강조 안', () => {
		for (const md of ['$$x$$', '설명 $$x$$', '$$x$$ 설명', '- $$x$$', '- 설명 $$x$$', '> $$x$$', '| a |\n|---|\n| $$x$$ |', '**$$x$$**']) {
			expect(lines(md), md).toHaveLength(1);
		}
	});
	it('행 번호는 수식 위치', () => {
		expect(lines('첫 줄\n\n둘째 $$x$$\n\n$$y$$')).toEqual([3, 5]);
	});
	it('정상 블록 수식·인라인 $식$·코드 안 $$는 통과', () => {
		for (const md of ['$$\nx\n$$', '$x$ 와 $y$', '`$$x$$`', '```\n$$x$$\n```']) expect(lines(md), md).toEqual([]);
	});
});
