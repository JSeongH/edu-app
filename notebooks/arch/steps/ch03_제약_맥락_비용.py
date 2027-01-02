CELLS = [
    ("md", """# 3장 실습 · 제약, 가정, 용량 어림

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 이 노트북의 수치(후보, 위험 점수, 규모, 단가)는 모두 3장의 가정이다. 표준 라이브러리만 쓴다."""),
    ("run", """import math

CANDIDATES = [
    {"이름": "모놀리스", "언어": "python", "인원": 2, "개월": 4, "월비용": 10, "국내": True},
    {"이름": "모듈러 모놀리스", "언어": "python", "인원": 3, "개월": 5, "월비용": 10, "국내": True},
    {"이름": "마이크로서비스(Python)", "언어": "python", "인원": 6, "개월": 9, "월비용": 40, "국내": True},
    {"이름": "마이크로서비스(Go)", "언어": "go", "인원": 6, "개월": 10, "월비용": 40, "국내": True},
    {"이름": "서버리스 함수", "언어": "python", "인원": 2, "개월": 7, "월비용": 8, "국내": True},
    {"이름": "모놀리스(Java)", "언어": "java", "인원": 3, "개월": 5, "월비용": 12, "국내": True},
    {"이름": "모놀리스+검색 엔진", "언어": "python", "인원": 3, "개월": 6, "월비용": 35, "국내": True},
    {"이름": "해외 쇼핑몰 솔루션", "언어": "없음", "인원": 1, "개월": 1, "월비용": 20, "국내": False},
]
CONSTRAINTS = [
    ("기술", lambda c: c["언어"] in ("python", "없음")),
    ("조직", lambda c: c["인원"] <= 3),
    ("일정", lambda c: c["개월"] <= 6),
    ("예산", lambda c: c["월비용"] <= 30),
    ("규제", lambda c: c["국내"]),
]
BASE = {"사용자": 20_000, "검색": 10, "전환율": 0.05, "피크비율": 0.20,
        "책": 50_000, "책KB": 2, "주문KB": 1, "결과수": 10}
print('준비 완료')"""),
    ("md", """## 1. 제약으로 후보 거르기

`funnel(cands, constraints)`는 `(남은 이름 목록, 단계별 남은 수 목록)`을 돌려준다. 단계별 남은 수는 시작 수부터 제약 하나를 지날 때마다의 수를 차례로 담는다. 예: 3-2절 순서면 `[8, 6, 5, 4, 3, 2]`. 남은 이름은 원래 후보 순서를 지킨다.

<details><summary>힌트</summary>

`left = [c for c in left if ok(c)]`를 제약마다 반복하고, 그때마다 `len(left)`를 모은다.

</details>"""),
    ("todo", """def funnel(cands, constraints):
    return ...""", """def funnel(cands, constraints):
    left = list(cands)
    counts = [len(left)]
    for _, ok in constraints:
        left = [c for c in left if ok(c)]
        counts.append(len(left))
    return [c["이름"] for c in left], counts"""),
    ("run", """names, counts = funnel(CANDIDATES, CONSTRAINTS)
assert names == ["모놀리스", "모듈러 모놀리스"] and counts == [8, 6, 5, 4, 3, 2]
names2, counts2 = funnel(CANDIDATES, CONSTRAINTS[::-1])
assert names2 == names and counts2 == [8, 7, 4, 3, 3, 2]
assert funnel(CANDIDATES, []) == ([c["이름"] for c in CANDIDATES], [8])
print('통과')"""),
    ("sol", """제약은 "그리고"로 묶이므로 순서를 바꿔도 남는 이름은 같다. 단계별 남은 수는 순서에 따라 달라진다."""),
    ("md", """## 2. 위험 정렬

위험은 `(설명, 가능성, 영향)` 튜플이다. `rank(risks)`는 점수(가능성 × 영향)가 큰 순서로, 점수가 같으면 영향이 큰 순서로 정렬한 새 리스트를 돌려준다. 둘 다 같으면 원래 순서를 지킨다.

<details><summary>힌트</summary>

`sorted`의 `key`에 `(-점수, -영향)` 튜플을 준다. `sorted`는 안정 정렬이라 나머지가 같으면 원래 순서가 남는다.

</details>"""),
    ("todo", """def rank(risks):
    return ...""", """def rank(risks):
    return sorted(risks, key=lambda r: (-r[1] * r[2], -r[2]))"""),
    ("run", """R = [("가", 3, 2), ("나", 2, 3), ("다", 1, 5), ("라", 4, 1), ("마", 3, 2)]
assert [r[0] for r in rank(R)] == ["나", "가", "마", "다", "라"]
assert rank([]) == [] and R[0][0] == "가"
print('통과')"""),
    ("sol", """점수가 같은 가(3×2)와 나(2×3)는 영향으로 가른다. 가와 마는 점수와 영향이 모두 같아 원래 순서(가, 마)가 남는다."""),
    ("md", """## 3. 사람 사이를 넘는 의존

`deps`는 `(쓰는 쪽, 쓰이는 쪽)` 목록이고, `owner`는 기능 → 맡은 사람 딕셔너리다. `cross_count(deps, owner)`는 두 기능의 맡은 사람이 다른 의존의 수를 돌려준다.

<details><summary>힌트</summary>

`owner[a] != owner[b]`인 쌍을 센다.

</details>"""),
    ("todo", """DEPS = [
    ("장바구니", "검색"), ("검색", "재고"), ("주문", "장바구니"),
    ("주문", "결제"), ("주문", "재고"), ("주문", "배송 알림"),
]

def cross_count(deps, owner):
    return ...""", """DEPS = [
    ("장바구니", "검색"), ("검색", "재고"), ("주문", "장바구니"),
    ("주문", "결제"), ("주문", "재고"), ("주문", "배송 알림"),
]

def cross_count(deps, owner):
    return sum(1 for a, b in deps if owner[a] != owner[b])"""),
    ("run", """ROUND_ROBIN = {"검색": "가", "장바구니": "나", "주문": "다", "결제": "가", "재고": "나", "배송 알림": "다"}
BY_FLOW = {"주문": "가", "결제": "가", "배송 알림": "가", "장바구니": "나", "검색": "다", "재고": "다"}
ONE = {k: "가" for k in ROUND_ROBIN}
assert cross_count(DEPS, ROUND_ROBIN) == 5 and cross_count(DEPS, BY_FLOW) == 3
assert cross_count(DEPS, ONE) == 0 and cross_count(DEPS, dict(ONE, 주문="나")) == 4
print('통과')"""),
    ("sol", """한 사람이 모두 맡으면 넘는 의존은 0이다. 주문만 떼어 내면 주문에서 나가는 의존 넷이 모두 넘는다."""),
    ("md", """## 4. 요청 수와 초당 요청

`rps(a)`는 `(하루 요청, 평균 RPS, 피크 RPS)`를 돌려준다. 하루 요청은 검색(사용자 × 검색)과 주문(`round(사용자 × 전환율)`)의 합이다. 평균은 하루 86,400초로, 피크는 하루 요청 × 피크비율을 3,600초로 나눈다. 초당 요청은 반올림하지 않는다.

<details><summary>힌트</summary>

`searches = a["사용자"] * a["검색"]`부터 시작한다.

</details>"""),
    ("todo", """def rps(a):
    return ...""", """def rps(a):
    requests = a["사용자"] * a["검색"] + round(a["사용자"] * a["전환율"])
    return requests, requests / 86_400, requests * a["피크비율"] / 3600"""),
    ("run", """req, avg, peak = rps(BASE)
assert req == 201_000 and round(avg, 2) == 2.33 and round(peak, 2) == 11.17
assert math.isclose(peak / avg, 4.8)
req10, avg10, peak10 = rps(dict(BASE, 사용자=200_000))
assert req10 == 2_010_000 and math.isclose(peak10, peak * 10)
assert rps(dict(BASE, 전환율=0.10))[0] == 202_000
print('통과')"""),
    ("sol", """피크가 평균의 몇 배인지는 피크비율 × 24로, 사용자 수와 관계없다. 그래서 용량은 평균이 아니라 피크에 맞춘다."""),
    ("md", """## 5. 저장량과 대역폭

`storage_and_bandwidth(a)`는 `(1년 주문 MB, 피크 검색 KB/s)`를 돌려준다. 1KB = 1,000바이트, 1MB = 1,000KB로 센다. 1년은 365일이다. 피크 검색 KB/s는 피크 1시간의 초당 검색 수 × 결과수 × 책KB다.

<details><summary>힌트</summary>

하루 주문은 `round(사용자 × 전환율)`이다. 피크 초당 검색 수는 `사용자 × 검색 × 피크비율 / 3600`이다.

</details>"""),
    ("todo", """def storage_and_bandwidth(a):
    return ...""", """def storage_and_bandwidth(a):
    orders = round(a["사용자"] * a["전환율"])
    order_mb = orders * 365 * a["주문KB"] / 1000
    peak_search = a["사용자"] * a["검색"] * a["피크비율"] / 3600
    return order_mb, peak_search * a["결과수"] * a["책KB"]"""),
    ("run", """mb, kbs = storage_and_bandwidth(BASE)
assert math.isclose(mb, 365.0) and round(kbs, 1) == 222.2
mb2, kbs2 = storage_and_bandwidth(dict(BASE, 주문KB=4, 결과수=20))
assert math.isclose(mb2, 1460.0) and math.isclose(kbs2, kbs * 2)
print('통과')"""),
    ("sol", """주문 크기는 저장량만, 결과수는 대역폭만 움직인다. 단위를 1,000으로 셀지 1,024로 셀지는 계산 첫머리에 정해 둔다."""),
    ("md", """## 6. 민감도 배수

`sensitivity(base, changes)`는 가정을 바꾼 결과가 기준의 몇 배인지 `(하루 요청 배수, 피크 RPS 배수, 1년 주문 MB 배수)`로 돌려준다. 각 배수는 소수 셋째 자리에서 반올림한다(`round(x, 3)`). 4번 `rps`와 5번 `storage_and_bandwidth`를 다시 쓴다.

<details><summary>힌트</summary>

바꾼 가정은 `dict(base, **changes)`로 만든다.

</details>"""),
    ("todo", """def sensitivity(base, changes):
    return ...""", """def sensitivity(base, changes):
    a = dict(base, **changes)
    r0, _, p0 = rps(base)
    r1, _, p1 = rps(a)
    m0, m1 = storage_and_bandwidth(base)[0], storage_and_bandwidth(a)[0]
    return round(r1 / r0, 3), round(p1 / p0, 3), round(m1 / m0, 3)"""),
    ("run", """assert sensitivity(BASE, {"사용자": 200_000}) == (10.0, 10.0, 10.0)
assert sensitivity(BASE, {"검색": 20}) == (1.995, 1.995, 1.0)
assert sensitivity(BASE, {"전환율": 0.10}) == (1.005, 1.005, 2.0)
assert sensitivity(BASE, {"피크비율": 0.40}) == (1.0, 2.0, 1.0)
assert sensitivity(BASE, {}) == (1.0, 1.0, 1.0)
print('통과')"""),
    ("sol", """가정마다 움직이는 결과가 다르다. 전환율은 저장량을 두 배로 만들지만 요청 수는 0.5%만 움직인다."""),
    ("md", """## 7. 출시 뒤 배포 계획과 배포 횟수의 한도

월 가용성 목표는 출시 뒤 운영 중인 달에 적용된다. 허용 중단 시간은 2장 실습 5번에서 계산했으므로 아래 셀에 `downtime_budget(availability, days=30)`으로 주어져 있다. 배포로 멈춘 시간도 장애와 함께 허용 중단에 넣는다.

- `judge(plan, availability, days=30)`은 계획 `(서버 수, 월 배포 횟수, 배포당 중단 분, 장애 중단 분)`의 총 중단이 허용 시간 이하이면 `"통과"`, 넘으면 `"초과"`를 돌려준다.
- `max_deploys(stop, fail, availability, days=30)`은 배포당 중단 `stop`분(1 이상), 장애 중단 `fail`분일 때 허용 시간을 넘지 않는 가장 많은 월 배포 횟수를 정수로 돌려준다. 장애 중단만으로 허용 시간을 넘으면 `None`을 돌려준다.

<details><summary>힌트</summary>

부동소수점 오차 때문에 비교 전에 허용 시간을 `round(…, 6)`으로 다듬는다. 배포에 남는 시간은 `허용 시간 - fail`이고, 이를 `stop`으로 나눠 내림한다(`math.floor`).

</details>"""),
    ("run", """def downtime_budget(availability, days=30):
    return days * 24 * 60 * (1 - availability)

print('준비 완료')"""),
    ("todo", """def judge(plan, availability, days=30):
    return ...

def max_deploys(stop, fail, availability, days=30):
    return ...""", """def judge(plan, availability, days=30):
    _, deploys, stop, fail = plan
    ok = deploys * stop + fail <= round(downtime_budget(availability, days), 6)
    return "통과" if ok else "초과"

def max_deploys(stop, fail, availability, days=30):
    left = round(downtime_budget(availability, days), 6) - fail
    if left < 0:
        return None
    return math.floor(round(left / stop, 6))"""),
    ("run", """plans = [(1, 8, 5, 30), (1, 4, 5, 30), (1, 2, 5, 30), (2, 8, 0, 10)]
assert [judge(p, 0.999) for p in plans] == ["초과", "초과", "통과", "통과"]
assert judge((2, 8, 0, 10), 0.9999) == "초과" and judge((1, 0, 0, 43.2), 0.999) == "통과"
assert max_deploys(5, 30, 0.999) == 2 and max_deploys(5, 10, 0.999) == 6
assert max_deploys(5, 30, 0.999, days=31) == 2 and max_deploys(4, 30, 0.999, days=31) == 3
assert max_deploys(5, 28.2, 0.999) == 3 and max_deploys(5, 50, 0.999) is None
print('통과')"""),
    ("sol", """출시 뒤 서버 한 대로는 장애 30분을 빼고 남는 13.2분 안에서만 배포할 수 있어 월 2회가 한도다. 두 대로 한 대씩 바꿔 배포하면 배포 중단을 없앨 수 있지만 운영비와 운영할 일이 는다. 출시 전 배포는 운영 중인 주문 API를 멈추지 않으므로 이 계산에 들어가지 않는다."""),
]
