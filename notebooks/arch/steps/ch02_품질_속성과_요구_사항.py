CELLS = [
    ("md", """# 2장 실습 · 시나리오 검사기와 백분위

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 표준 라이브러리만 쓴다. 준비 셀의 이름(`FIELDS`, `LABEL`, `VAGUE`, `NUMBER_UNIT`)은 원고 2-4·2-5절과 같다."""),
    ("run", """import random
import re
import statistics

FIELDS = ("source", "stimulus", "environment", "artifact", "response", "measure")
LABEL = dict(zip(FIELDS, ("자극원", "자극", "환경", "대상", "응답", "응답 측정")))
VAGUE = ("빠르게", "빨라야", "충분히", "적절히", "안정적", "가능한 한", "많은", "쉽게")
NUMBER_UNIT = re.compile(r"\\d+(\\.\\d+)?\\s*(ms|초|분|시간|일|주|%|건|개)")

SEARCH = {
    "source": "책을 찾는 사용자",
    "stimulus": "제목이나 저자 낱말로 검색 요청",
    "environment": "저녁 피크 1시간(하루 요청의 20%가 몰린다, 가정)",
    "artifact": "검색 기능",
    "response": "일치하는 책 목록을 돌려준다",
    "measure": "피크 1시간 동안 응답 시간 p95 300ms 이하",
}

rng = random.Random(2027)
TIMES = []
for _ in range(1000):
    if rng.random() < 0.08:
        TIMES.append(400 + int(rng.random() * 1000))
    else:
        TIMES.append(60 + int(rng.random() * 120))
print('준비 완료')"""),
    ("md", """## 1. 빈 칸 찾기

시나리오 딕셔너리 `s`에서 비어 있는 칸의 한글 이름(`LABEL`)을 `FIELDS` 순서대로 목록으로 돌려준다. 키가 없거나, 값이 빈 문자열이거나, 공백뿐이면 빈 칸이다.

<details><summary>힌트</summary>

`s.get(f, "").strip()`이 빈 문자열이면 빈 칸이다.

</details>"""),
    ("todo", """def missing_fields(s):
    return ...""", """def missing_fields(s):
    return [LABEL[f] for f in FIELDS if not s.get(f, "").strip()]"""),
    ("run", """assert missing_fields(SEARCH) == []
assert missing_fields({"artifact": "검색", "response": "빨라야 한다"}) == ["자극원", "자극", "환경", "응답 측정"]
assert missing_fields({**SEARCH, "environment": "   "}) == ["환경"]
assert missing_fields({}) == list(LABEL.values())
print('통과')"""),
    ("sol", """칸 이름을 한 곳(`FIELDS`)에 모아 두면 검사 순서가 늘 같다. 공백만 있는 칸도 비었다고 봐야 "채운 척"을 걸러 낸다."""),
    ("md", """## 2. 응답 측정 검사

응답 측정 문장 `text`가 숫자와 단위(`NUMBER_UNIT`)를 포함하고, `VAGUE`의 낱말을 하나도 포함하지 않으면 `True`를 돌려준다.

<details><summary>힌트</summary>

`NUMBER_UNIT.search(text)`와 `any(w in text for w in VAGUE)`를 함께 쓴다.

</details>"""),
    ("todo", """def measure_ok(text):
    return ...""", """def measure_ok(text):
    return bool(NUMBER_UNIT.search(text)) and not any(w in text for w in VAGUE)"""),
    ("run", """assert measure_ok(SEARCH["measure"]) is True
assert measure_ok("충분히 빠르게") is False
assert measure_ok("신속히 응답") is False
assert measure_ok("가능한 한 300ms 이하") is False
assert measure_ok("월간 중복 주문 0건") is True
assert measure_ok("2주 이내, 주문 코드 수정 0줄") is True
print('통과')"""),
    ("sol", """숫자와 단위가 있어도 "가능한 한"이 붙으면 합격선이 흐려진다. 두 조건을 모두 봐야 한다. 이 검사는 형식만 본다. 숫자가 타당한지는 사람이 검토한다."""),
    ("md", """## 3. 최근접 순위 방식의 백분위

값 목록 `values`(1개 이상)와 정수 `p`(1~100)를 받아, 정렬한 뒤 ⌈p × n / 100⌉번째 값을 돌려준다. 실수 곱셈을 쓰지 말고 정수만으로 올림을 계산한다.

<details><summary>힌트</summary>

⌈a / b⌉는 양의 정수에서 `(a + b - 1) // b`다. 순위는 1부터 세므로 목록 번호는 하나 작다.

</details>"""),
    ("todo", """def percentile(values, p):
    return ...""", """def percentile(values, p):
    s = sorted(values)
    k = (p * len(s) + 99) // 100
    return s[k - 1]"""),
    ("run", """ten = [120, 95, 130, 110, 100, 105, 900, 115, 125, 98]
assert (percentile(ten, 50), percentile(ten, 90), percentile(ten, 95)) == (110, 130, 900)
assert percentile(list(range(1, 101)), 7) == 7
assert percentile([42], 95) == 42 and percentile([3, 1, 2], 100) == 3
assert all(percentile(list(range(1, 201)), p) == 2 * p for p in range(1, 101))
print('통과')"""),
    ("sol", """`math.ceil(0.07 * 100)`은 0.07이 2진수로 정확히 담기지 않아 8이 된다. 정수 나눗셈으로 올리면 이런 어긋남이 없다."""),
    ("md", """## 4. 요약하고 목표 판정하기

`summarize(values)`는 `{"mean": 평균(소수 첫째 자리 반올림), "p50": ..., "p95": ...}`를 돌려준다. 백분위는 3번의 `percentile`을 쓴다. `meets_p95(values, limit_ms)`는 p95가 `limit_ms` 이하이면 `True`다.

<details><summary>힌트</summary>

평균은 `round(statistics.mean(values), 1)`이다.

</details>"""),
    ("todo", """def summarize(values):
    return ...

def meets_p95(values, limit_ms):
    return ...""", """def summarize(values):
    return {"mean": round(statistics.mean(values), 1),
            "p50": percentile(values, 50),
            "p95": percentile(values, 95)}

def meets_p95(values, limit_ms):
    return percentile(values, 95) <= limit_ms"""),
    ("run", """assert summarize(TIMES) == {"mean": 180.7, "p50": 122, "p95": 722}
assert summarize(TIMES)["mean"] <= 300 and meets_p95(TIMES, 300) is False
fast = [t for t in TIMES if t < 300]
assert meets_p95(fast, 300) is True
assert summarize([5, 1, 4, 2, 30]) == {"mean": 8.4, "p50": 4, "p95": 30}
print('통과')"""),
    ("sol", """같은 목록이 평균으로는 300ms를 지키고 p95로는 어긴다. 응답 시간 목표를 평균으로만 적으면 느린 8%가 보이지 않는다."""),
    ("md", """## 5. 허용 중단 시간

가용성 목표 `availability`(예: 0.999)와 기간 `days`를 받아, 그 기간에 멈춰도 되는 시간을 분 단위로 소수 첫째 자리까지 반올림해 돌려준다."""),
    ("todo", """def allowed_downtime_minutes(availability, days=30):
    return ...""", """def allowed_downtime_minutes(availability, days=30):
    return round(days * 24 * 60 * (1 - availability), 1)"""),
    ("run", """assert allowed_downtime_minutes(0.999) == 43.2
assert allowed_downtime_minutes(0.9995) == 21.6
assert allowed_downtime_minutes(0.99, days=7) == 100.8
assert allowed_downtime_minutes(1.0) == 0.0
print('통과')"""),
    ("sol", """9를 하나 더할 때마다 허용 중단이 열 배 줄어든다. 99.9%의 43분은 배포 몇 번이면 다 쓰는 시간이다."""),
    ("md", """## 6. 효용 트리 잎 정렬

잎은 `(시나리오, 중요도, 난이도)` 튜플이고 중요도와 난이도는 `"H"`, `"M"`, `"L"` 가운데 하나다. 중요도가 높은 것부터, 같으면 난이도가 높은 것부터 정렬한 새 목록을 돌려준다. 둘 다 같으면 원래 순서를 지킨다.

<details><summary>힌트</summary>

`{"H": 0, "M": 1, "L": 2}`로 바꾼 두 값을 정렬 키로 쓴다. `sorted`는 안정 정렬이다.

</details>"""),
    ("todo", """def sort_leaves(leaves):
    return ...""", """def sort_leaves(leaves):
    rank = {"H": 0, "M": 1, "L": 2}
    return sorted(leaves, key=lambda x: (rank[x[1]], rank[x[2]]))"""),
    ("run", """leaves = [("첫 주문", "L", "L"), ("검색", "H", "M"), ("가용성", "H", "H"),
          ("결제 확장", "M", "L"), ("중복", "H", "M"), ("카드 번호", "H", "L")]
assert [x[0] for x in sort_leaves(leaves)] == ["가용성", "검색", "중복", "카드 번호", "결제 확장", "첫 주문"]
assert leaves[0][0] == "첫 주문"
assert sort_leaves([]) == []
print('통과')"""),
    ("sol", """(H, H)는 중요하면서 어려워 구조를 정할 때 먼저 시험한다. 원래 목록을 바꾸지 않도록 `sorted`로 새 목록을 만든다."""),
    ("md", """## 7. 충돌하는 결정 찾기

`tactics`는 `{결정: {하위 특성: "+" 또는 "-"}}`다(이름은 원고 2-3절). 좋아지는 속성과 나빠지는 속성이 함께 있는 결정의 이름을 원래 순서대로 목록으로 돌려준다."""),
    ("todo", """def find_conflicts(tactics):
    return ...""", """def find_conflicts(tactics):
    out = []
    for name, effects in tactics.items():
        values = set(effects.values())
        if "+" in values and "-" in values:
            out.append(name)
    return out"""),
    ("run", """TACTICS = {
    "느린 비밀번호 해시": {"기밀성": "+", "시간 반응성": "-"},
    "입력 검사를 한 함수에 모으기": {"무결성": "+", "수정 용이성": "+"},
    "주문 서버를 두 대 두기": {"가용성": "+", "분석성": "-"},
    "검사 없이 외부 입력을 그대로 저장": {"무결성": "-", "기능 정확성": "-"},
}
assert find_conflicts(TACTICS) == ["느린 비밀번호 해시", "주문 서버를 두 대 두기"]
assert find_conflicts({}) == []
print('통과')"""),
    ("sol", """충돌 목록은 "하지 말라"는 뜻이 아니다. 얼마나 내줘도 되는지를 시나리오의 응답 측정으로 정해야 한다는 표시다."""),
]
