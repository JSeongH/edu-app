CELLS = [
    ("md", """# 21장 실습 · 평가와 진화

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 책방 코드는 21-3절처럼 `경로 → 소스` 딕셔너리로 적고, 파일을 만들지 않는다. 난수는 쓰지 않으므로 같은 코드는 늘 같은 결과를 낸다. 표준 라이브러리만 쓴다."""),
    ("run", """import ast, io, math, unittest
from graphlib import TopologicalSorter, CycleError

TREE = {  # 21-3절의 나무를 더 줄인 판. 경로의 첫 폴더가 모듈이다
    "catalog/__init__.py": 'def get_book(book_id):\\n    return {"book_id": book_id}\\n',
    "cart/__init__.py": 'import catalog\\n',
    "inventory/__init__.py": 'import catalog\\n',
    "ordering/__init__.py": 'import cart, catalog, inventory\\n',
    "payment/__init__.py": 'from ordering import place_order\\n',
    "notification/__init__.py": 'def notify_shipped(user, count):\\n    return f"{user}: {count}권 발송"\\n',
}
ALLOWED = {"catalog": [], "cart": ["catalog"], "ordering": ["cart", "catalog", "inventory"],  # 9장 9-2절
           "payment": ["ordering"], "inventory": ["catalog"], "notification": []}

def module_graph(tree):  # 다른 모듈로 가는 절대 import만 간선으로 본다
    graph = {path.split("/")[0]: set() for path in tree}
    for path, src in tree.items():
        me = path.split("/")[0]
        for node in ast.walk(ast.parse(src)):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 else [])
            for name in names:
                top = name.split(".")[0]
                if top in graph and top != me:
                    graph[me].add(top)
    return {m: sorted(deps) for m, deps in graph.items()}

def find_cycle(graph):  # 5장 5-6절과 같다
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as e:
        return e.args[1]
    return None

def run_fitness(tree, case):  # 21-3절과 같다: (실행한 시험 수, 실패한 시험 이름)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(type("Changed", (case,), {"tree": tree}))
    result = unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    return result.testsRun, sorted(t._testMethodName for t, _ in result.failures + result.errors)

print(module_graph(TREE))"""),
    ("md", """## 1. 민감점·트레이드오프점과 위험·비위험

`classify(d, margin_limit=0.2)`를 완성한다. 21-2절과 같은 규칙이다.

- 영향(`d["영향"]`)을 주는 품질 속성이 둘 이상이면 `"트레이드오프점"`, 하나면 `"민감점"`.
- 근거(`d["근거"]`)가 `"시험"`이 아니고 여유(`d["여유"]`)가 `margin_limit` 미만이면 `"위험"`, 아니면 `"비위험"`.
- `(점, 위험 여부)` 튜플을 돌려준다. 근거가 시험이면 여유가 `None`이어도 오류 없이 비위험이다.

<details><summary>힌트</summary>

`d["근거"] != "시험" and d["여유"] < margin_limit`. `and`는 앞쪽이 거짓이면 뒤쪽을 계산하지 않으므로 `None < 0.2`가 돌지 않는다.

</details>"""),
    ("todo", """def classify(d, margin_limit=0.2):
    return ...""", """def classify(d, margin_limit=0.2):
    point = "트레이드오프점" if len(d["영향"]) >= 2 else "민감점"
    risky = d["근거"] != "시험" and d["여유"] < margin_limit
    return point, "위험" if risky else "비위험\""""),
    ("run", """adr8 = {"영향": {"가용성": "+", "규모 확장성": "-"}, "근거": "가정", "여유": 0.0}
adr6 = {"영향": {"수정 용이성": "+", "분석성": "-"}, "근거": "시험", "여유": None}
adr11 = {"영향": {"시간 반응성": "+"}, "근거": "가정", "여유": 0.11}
assert classify(adr8) == ("트레이드오프점", "위험")
assert classify(adr6) == ("트레이드오프점", "비위험")
assert classify(adr11) == ("민감점", "위험")
assert classify(adr11, margin_limit=0.1) == ("민감점", "비위험")
assert classify({"영향": {"가용성": "+"}, "근거": "모형", "여유": 0.2}) == ("민감점", "비위험")  # 20%는 미만이 아니다
print('통과')"""),
    ("sol", """여유 기준을 0.2에서 0.1로 낮추면 ADR-0011이 비위험으로 바뀐다. 기준은 이 과목이 예로 정한 값이다. 그래서 분류 결과와 함께 기준도 평가 기록에 적는다(21-7절 표의 "포기하는 것")."""),
    ("md", """## 2. 허용 그래프에 없는 의존 간선

`forbidden_edges(graph, allowed)`를 완성한다. `graph`의 간선 `(a, b)` 가운데 `b`가 `allowed`의 `a` 목록에 없는 것을 정렬한 목록으로 돌려준다. `allowed`에 없는 모듈 `a`는 아무것도 import하면 안 되는 것으로 본다.

<details><summary>힌트</summary>

`allowed.get(a, [])`로 없는 모듈을 빈 목록으로 다룬다. 결과는 `sorted(...)`로 정렬한다.

</details>"""),
    ("todo", """def forbidden_edges(graph, allowed):
    return ...""", """def forbidden_edges(graph, allowed):
    return sorted((a, b) for a in graph for b in graph[a] if b not in allowed.get(a, []))"""),
    ("run", """assert forbidden_edges(module_graph(TREE), ALLOWED) == []
g = dict(module_graph(TREE), notification=["ordering"], cart=["catalog", "inventory"])
assert forbidden_edges(g, ALLOWED) == [("cart", "inventory"), ("notification", "ordering")]
assert forbidden_edges({"search": ["catalog"]}, ALLOWED) == [("search", "catalog")]
print('통과')"""),
    ("sol", """알림이 주문을 import하는 간선은 순환을 만들지 않는다. 그래서 순환 검사만으로는 놓치고, 허용 그래프와 견줘야 잡힌다(21-4절). 허용 목록에 없는 새 모듈을 빈 목록으로 보는 것은 새 모듈을 만들 때 허용 그래프도 함께 고치게 하려는 것이다."""),
    ("md", """## 3. 규칙마다 시험 하나인 적합도 함수 모음

`Fitness(unittest.TestCase)`를 완성한다. 클래스 속성 `tree`의 나무에 대해 시험 둘을 둔다.

- `test_no_cycle`: `find_cycle(module_graph(self.tree))`가 `None`이다(ADR-0003).
- `test_allowed_edges`: `forbidden_edges(module_graph(self.tree), ALLOWED)`가 빈 목록이다(9장 9-2절).

두 메서드 이름은 꼭 `test_`로 시작해야 한다. 그래야 로더가 시험으로 만든다.

<details><summary>힌트</summary>

`self.assertIsNone(...)`과 `self.assertEqual(..., [])`을 쓴다. `run_fitness`는 준비 셀에 있다.

</details>"""),
    ("todo", """class Fitness(unittest.TestCase):
    tree = TREE

    def test_no_cycle(self):
        ...

    def test_allowed_edges(self):
        ...""", """class Fitness(unittest.TestCase):
    tree = TREE

    def test_no_cycle(self):            # ADR-0003(5장)
        self.assertIsNone(find_cycle(module_graph(self.tree)))

    def test_allowed_edges(self):       # 9장 9-2절의 의존 그래프
        self.assertEqual(forbidden_edges(module_graph(self.tree), ALLOWED), [])"""),
    ("run", """assert run_fitness(TREE, Fitness) == (2, [])
loop = dict(TREE, **{"inventory/__init__.py": 'import catalog, ordering\\n'})
assert run_fitness(loop, Fitness) == (2, ["test_allowed_edges", "test_no_cycle"])
notify = dict(TREE, **{"notification/__init__.py": 'import ordering\\n'})
assert run_fitness(notify, Fitness) == (2, ["test_allowed_edges"])
print('통과')"""),
    ("sol", """재고가 주문을 import하면 ordering → inventory → ordering 순환이 생겨 두 시험이 함께 실패한다. 알림이 주문을 import하면 허용 그래프 시험 하나만 실패한다. 실패한 시험 이름이 어긴 규칙을 가리킨다(21-4절)."""),
    ("md", """## 4. 최근접 순위 p95로 지연 적합도 함수

- `p95(values)`: 2장 2-6절의 최근접 순위 방식. 정렬한 뒤 ⌈0.95 × n⌉번째 값(1부터 센다)을 돌려준다. 보간하지 않는다.
- `latency_fitness(values, target_ms=300)`: `(p95 값, p95 값이 target_ms 이하인가)`를 돌려준다.

<details><summary>힌트</summary>

`sorted(values)[math.ceil(0.95 * len(values)) - 1]`. 리스트의 자리는 0부터 세므로 1을 뺀다.

</details>"""),
    ("todo", """def p95(values):
    return ...

def latency_fitness(values, target_ms=300):
    return ...""", """def p95(values):
    return sorted(values)[math.ceil(0.95 * len(values)) - 1]

def latency_fitness(values, target_ms=300):
    worst = p95(values)
    return worst, worst <= target_ms"""),
    ("run", """assert p95([1] * 18 + [900, 40]) == 40
assert p95(list(range(100, 0, -1))) == 95
assert p95([7]) == 7
assert latency_fitness([1] * 18 + [900, 40]) == (40, True)
assert latency_fitness([200] * 10 + [301] * 10) == (301, False)
assert latency_fitness([300] * 20) == (300, True)              # 300ms 이하이므로 통과
print('통과')"""),
    ("sol", """가장 느린 한 건(900ms)은 p95에 나타나지 않는다. p95 시험은 지연만 재므로, 캐시를 꺼서 DB 이용률이 1을 넘는 변경도 지연이 목표 안이면 통과한다. 적합도 함수는 잰 것만 지킨다(21-5절)."""),
    ("md", """## 5. 알려진 위반 목록으로 새 위반과 지울 항목

`ratchet(found, known)`을 완성한다. `found`는 검사가 찾은 위반 `(경로, 줄 번호, 종류, 대상)`의 목록이고, `known`은 `(경로, 종류, 대상)`의 집합이다. 줄 번호는 빼고 비교한다.

- `"새 위반"`: 지금 찾은 것 가운데 `known`에 없는 것(정렬한 목록).
- `"목록에서 지울 것"`: `known` 가운데 지금 찾지 못한 것(정렬한 목록).

<details><summary>힌트</summary>

`now = {(path, kind, target) for path, _, kind, target in found}` 다음 집합 빼기 두 번.

</details>"""),
    ("todo", """def ratchet(found, known):
    return ...""", """def ratchet(found, known):
    now = {(path, kind, target) for path, _, kind, target in found}
    return {"새 위반": sorted(now - known), "목록에서 지울 것": sorted(known - now)}"""),
    ("run", """KNOWN = {("cart/__init__.py", "밑줄 이름", "catalog._BOOKS")}
old = [("cart/__init__.py", 2, "밑줄 이름", "catalog._BOOKS")]
assert ratchet(old, KNOWN) == {"새 위반": [], "목록에서 지울 것": []}
moved = [("cart/__init__.py", 5, "밑줄 이름", "catalog._BOOKS")]   # 위에 줄이 더해졌다
assert ratchet(moved, KNOWN) == {"새 위반": [], "목록에서 지울 것": []}
new = [("ordering/_service.py", 1, "내부 파일", "inventory._store")]
assert ratchet(new, KNOWN) == {"새 위반": [("ordering/_service.py", "내부 파일", "inventory._store")],
                               "목록에서 지울 것": [("cart/__init__.py", "밑줄 이름", "catalog._BOOKS")]}
assert ratchet([], set()) == {"새 위반": [], "목록에서 지울 것": []}
print('통과')"""),
    ("sol", """위반 수만 세면 고친 하나와 새로 생긴 하나가 서로 지워져 0으로 보인다. 집합으로 비교하면 두 칸이 모두 드러난다. 목록에서 지울 것도 실패로 보므로 목록은 줄기만 한다(21-6절)."""),
    ("md", """## 6. 단계마다 오류율로 이전 비율을 정하는 파사드 판정

`migrate(stages, new_error, base=0.002, margin=0.005)`를 완성한다. `stages`는 새 쪽으로 보내는 비율(%)을 오르는 순서로 적은 목록이고, `new_error`는 비율 → 그 단계에서 관찰한 새 쪽 오류율이다.

- 단계를 차례로 밟는다. 새 쪽 오류율이 `base + margin` 이하이면 그 비율로 진행한다.
- 넘으면 멈추고, 바로 앞에서 진행한 비율(처음이면 0)로 되돌린다.
- `(마지막에 남은 비율, 되돌린 단계의 비율 또는 None)`을 돌려준다.

<details><summary>힌트</summary>

`current = 0`에서 시작해 `for p in stages:` 안에서 기준을 넘으면 `return current, p`, 아니면 `current = p`. 끝까지 가면 `return current, None`.

</details>"""),
    ("todo", """def migrate(stages, new_error, base=0.002, margin=0.005):
    return ...""", """def migrate(stages, new_error, base=0.002, margin=0.005):
    current = 0
    for p in stages:
        if new_error[p] > base + margin:
            return current, p
        current = p
    return current, None"""),
    ("run", """STAGES = [5, 25, 50, 100]
observed = {5: 0.0, 25: 0.001, 50: 0.0015, 100: 0.3817}        # 21-7절의 관찰
assert migrate(STAGES, observed) == (50, 100)
assert migrate(STAGES, {5: 0.0, 25: 0.002, 50: 0.004, 100: 0.006}) == (100, None)
assert migrate(STAGES, {5: 0.02, 25: 0.0, 50: 0.0, 100: 0.0}) == (0, 5)
assert migrate(STAGES, {5: 0.0, 25: 0.0, 50: 0.099, 100: 0.5}) == (25, 50)   # 용량 5.0일 때
print('통과')"""),
    ("sol", """되돌린 뒤에도 앞 단계의 비율은 새 서비스에 남는다. 한 번에 바꿨다면 되돌아갈 곳은 옛 시스템 전체뿐이다. 실제 파사드는 사용자 id처럼 바뀌지 않는 값으로 쪽을 정해야 한 사용자가 두 시스템을 오가지 않는다(21-7절)."""),
    ("md", """## 7. 분기 기록으로 켜진 "다시 볼 신호"

- `current(adr_id, log)`: 상태가 `"대체: ADR-NNNN"`이면 그 번호를 따라가, 대체되지 않은 기록의 번호를 돌려준다(21-8절).
- `lit_signals(signals, quarter)`: `signals`는 기록 번호 → 분기 기록을 받아 참·거짓을 내는 함수다. 참인 기록의 번호를 정렬한 목록으로 돌려준다.

<details><summary>힌트</summary>

`while log[adr_id].startswith("대체"): adr_id = log[adr_id].split()[-1]`. `sorted(adr for adr, rule in signals.items() if rule(quarter))`.

</details>"""),
    ("todo", """def current(adr_id, log):
    return ...

def lit_signals(signals, quarter):
    return ...""", """def current(adr_id, log):
    while log[adr_id].startswith("대체"):
        adr_id = log[adr_id].split()[-1]
    return adr_id

def lit_signals(signals, quarter):
    return sorted(adr for adr, rule in signals.items() if rule(quarter))"""),
    ("run", """LOG = {"ADR-0005": "대체: ADR-0006", "ADR-0006": "채택", "ADR-0011": "대체: ADR-0030",
       "ADR-0030": "대체: ADR-0031", "ADR-0031": "채택"}
assert current("ADR-0005", LOG) == "ADR-0006" and current("ADR-0006", LOG) == "ADR-0006"
assert current("ADR-0011", LOG) == "ADR-0031"
SIGNALS = {"ADR-0012": lambda q: q["잰 적중률"] < 0.60,
           "ADR-0009": lambda q: q["죽은 편지 큐가 찬 횟수"] >= 3,
           "ADR-0008": lambda q: q["깨지는 변경 요청"] >= 2}
assert lit_signals(SIGNALS, {"잰 적중률": 0.55, "죽은 편지 큐가 찬 횟수": 0, "깨지는 변경 요청": 1}) == ["ADR-0012"]
assert lit_signals(SIGNALS, {"잰 적중률": 0.66, "죽은 편지 큐가 찬 횟수": 3, "깨지는 변경 요청": 2}) == ["ADR-0008", "ADR-0009"]
assert lit_signals(SIGNALS, {"잰 적중률": 0.60, "죽은 편지 큐가 찬 횟수": 2, "깨지는 변경 요청": 0}) == []
print('통과')"""),
    ("sol", """적중률 55%면 ADR-0012의 신호가 켜지고, ADR-0011의 두 배 부하 DB 이용률은 1.56 × 0.45 = 0.702로 기준 0.7을 넘는다. 적중률을 올리면 결정은 그대로 두고 맥락에 새 측정값을 더하고, 구조를 바꾸면 새 기록을 쓰고 옛 기록을 "대체: ADR-NNNN"으로 바꾼다(21-8절)."""),
]
