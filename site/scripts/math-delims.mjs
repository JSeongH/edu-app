// 원고에서 `$$식$$`처럼 한 줄 안에 쓴 수식을 찾는다. remark-math는 이것을 인라인 수식으로 읽어
// 블록 수식처럼 크게 그리지도, 가로 스크롤하지도 않는다. 블록 수식은 `$$` 줄 사이에 쓴다.
import { visit } from 'unist-util-visit';

export function doubleDollarInline(tree, source) {
	const found = [];
	visit(tree, 'inlineMath', (node) => {
		if (source.slice(node.position.start.offset, node.position.end.offset).startsWith('$$')) found.push(node);
	});
	return found;
}
