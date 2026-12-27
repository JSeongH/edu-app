export const sources = ['팁2', '정보', 'study', '자료'].map((category) => {
	const channel = category === '팁2' ? 'characterai' : 'alpaca';
	const tag = category === '팁2' ? '팁/정보' : category === 'study' ? '스터디' : category;
	return {
		category, channel, tag,
		label: (channel === 'characterai' ? 'AI 채팅' : '알파카') + ' · ' + tag,
		url: 'https://arca.live/b/' + channel + '?category=' + encodeURIComponent(category),
	};
});
