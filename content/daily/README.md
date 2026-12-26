# 오늘의 학습 자료 (content/daily)

매일 아침 Claude 예약 작업이 하루치 파일을 하나씩 더한다. 사이트의 `/daily/`(오늘의 학습)와 묶음별 모아 보기가 이 폴더를 읽는다(`site/src/lib/daily.ts`). 파일 이름은 한국 시간 날짜(`YYYY-MM-DD`)이고, 파일 안의 `date`도 같아야 한다. 이름이 `_`로 시작하는 파일은 보조 자료라 화면에 나오지 않는다.

2026-12-22~26 파일은 Claude Duet 채널에 올라온 내용을 옮긴 백업이다(`source` 칸).

| 폴더 | 올리는 시각(KST) | 형식 |
|---|---|---|
| `toeic/` | 07:44 | JSON |
| `news/` | 07:52 | JSON |
| `algorithm/` | 08:13 | 마크다운(프런트매터 + 본문) |
| `jobs/` | 08:47 | JSON |

## toeic/YYYY-MM-DD.json

```json
{
  "date": "2026-12-26",
  "words": [{ "word": "amenity", "meaning": "편의 시설", "example": "hotel amenities 호텔 편의 시설" }],
  "review": { "kind": "daily", "items": [{ "word": "authorize", "meaning": "승인하다, 권한을 주다" }] },
  "source": "Claude 예약 작업"
}
```

- `words`는 15개. 이 폴더의 모든 날짜 파일과 `_earlier-words.json`에 있는 단어와 겹치지 않는다.
- `review.kind`는 `daily`(어제 단어 5개) 또는 `weekly`(일요일, 이번 주 단어 10개). 보기 순서와 정답은 화면이 만든다.

## news/YYYY-MM-DD.json

```json
{
  "date": "2026-12-26",
  "lead": "트럼프 대통령이 반도체 수출통제법에 서명하겠다고 했어요.",
  "items": [{ "title": "굵은 제목", "summary": "무슨 일인지 한 문장. 나에게 왜 중요한지 한 문장.", "source": "https://기사 주소" }],
  "terms": [{ "term": "경상수지", "meaning": "쉬운 설명 한두 문장" }],
  "source": "Claude 예약 작업"
}
```

- `items`는 3개, `terms`는 2~3개. 숫자는 출처에 나온 그대로. 큰 후속 소식은 제목을 `후속:`으로 시작한다.

## algorithm/YYYY-MM-DD.md

```markdown
---
date: 2026-12-26
order: 4
topic: 이분 탐색
problem: 가격대 검색
source: Claude 예약 작업
---

## 어제 문제 풀이: (어제 문제 제목)
## 개념
## 예시
## 쓰이는 곳
## 오늘의 연습 문제: (문제 제목)
```

- `order`는 지금까지 다룬 주제 수(1부터). 소제목은 `##`만 쓴다. 코드는 ```python 블록. 연습 문제의 정답은 다음 날 파일의 첫 소제목에 쓴다.

## jobs/YYYY-MM-DD.json

```json
{
  "date": "2026-12-26",
  "lead": "새로 찾은 신입 지원 가능 AI 공고는 2건이에요.",
  "items": [{
    "id": "2026-12-26-1",
    "company": "회사", "role": "직무", "field": "AI",
    "condition": "신입, 학력 요건 표시 없음",
    "deadlineText": "2027년 1월 7일 마감", "deadline": "2027-01-07",
    "url": "https://공고 주소(쿼리·로그인 정보 없는 것만, 없으면 null)"
  }],
  "notes": ["공고에 대한 짧은 메모"],
  "source": "Claude 예약 작업"
}
```

- 이 폴더에 이미 있는 공고(같은 회사·직무)는 다시 넣지 않는다. `deadline`은 원문에서 확인한 날짜만, 상시·채용 시 마감은 `null`.
- 마감 임박(사흘 안) 목록은 화면이 모든 날짜 파일에서 계산한다.
