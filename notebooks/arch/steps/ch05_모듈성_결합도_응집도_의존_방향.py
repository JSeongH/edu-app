CELLS = [
    ("md", """# 5장 실습 · 의존 그래프 도구

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 표준 라이브러리 `ast`, `graphlib`, `collections`만 쓴다. 그래프는 `{모듈: [그 모듈이 import하는 모듈, ...]}` 모양의 딕셔너리다. 점검 셀은 순서가 흔들리지 않도록 정렬한 결과와 비교한다."""),
    ("run", """import ast
from collections import deque
from graphlib import TopologicalSorter, CycleError

# 책방 서비스: 순환이 있는 그래프(5-5절)와 고친 그래프(5-7절)
GRAPH = {
    "catalog": [],
    "cart": ["catalog"],
    "ordering": ["cart", "inventory", "notification", "payment"],
    "payment": [],
    "inventory": ["catalog", "ordering"],
    "notification": ["ordering"],
}
FIXED = dict(GRAPH, inventory=["catalog"], notification=[])
print('준비 완료')"""),
    ("md", """## 1. 소스에서 내부 import 뽑기

소스 문자열과 분석할 모듈 이름 집합 `known`을 받아, 소스가 import하는 모듈 가운데 `known`에 있는 것만 정렬한 목록으로 돌려준다. `import a.b`와 `from a.b import c`는 맨 앞 이름 `a`로 줄인다. 상대 가져오기(`from . import x`, `level` > 0)는 건너뛴다. 같은 모듈은 한 번만 넣는다.

<details><summary>힌트</summary>

`ast.walk(ast.parse(source))`로 노드를 돌며 `ast.Import`의 `names[i].name`과 `ast.ImportFrom`의 `module`을 모은다. `ast.walk`의 순서는 정해져 있지 않으므로 집합에 모았다가 `sorted`한다.

</details>"""),
    ("todo", """def internal_imports(source, known):
    return ...""", """def internal_imports(source, known):
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            found.add(node.module.split(".")[0])
    return sorted(found & known)"""),
    ("run", """known = {"cart", "catalog", "payment", "ordering"}
src = "import os\\nimport cart, payment.fake\\nfrom catalog import get_book\\nfrom catalog.search import q\\nfrom . import ordering\\n"
assert internal_imports(src, known) == ["cart", "catalog", "payment"]
assert internal_imports("def f():\\n    import ordering\\n", known) == ["ordering"]
assert internal_imports("x = 1\\n", known) == []
print('통과')"""),
    ("sol", """표준 모듈 `os`는 `known`과의 교집합에서 빠진다. 함수 안의 `import`도 트리 안에 있으므로 `ast.walk`가 찾는다. 상대 가져오기는 어느 패키지 기준인지 알아야 이름을 정할 수 있어 이 도구에서는 건너뛴다."""),
    ("md", """## 2. 순환 목록을 import 방향으로

`graph`에 순환이 있으면 `CycleError`가 알려 준 목록을 **import 방향**(앞 모듈이 뒤 모듈을 import한다)으로 바꿔 돌려주고, 없으면 `None`을 돌려준다. 목록의 처음과 끝은 같은 모듈이다.

<details><summary>힌트</summary>

`TopologicalSorter(graph).prepare()`를 `try`로 감싸고 `e.args[1]`을 읽는다. 그 목록은 선행자에서 다음으로, 곧 import 방향의 반대로 이어진다(5-6절).

</details>"""),
    ("todo", """def cycle_in_import_order(graph):
    return ...""", """def cycle_in_import_order(graph):
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as e:
        return e.args[1][::-1]
    return None"""),
    ("run", """def follows_imports(graph, cyc):
    return cyc[0] == cyc[-1] and all(b in graph[a] for a, b in zip(cyc, cyc[1:]))

three = {"a": ["b"], "b": ["c"], "c": ["a"]}
assert follows_imports(three, cycle_in_import_order(three))
assert follows_imports(GRAPH, cycle_in_import_order(GRAPH))
assert cycle_in_import_order(FIXED) is None
print('통과')"""),
    ("sol", """세 모듈짜리 순환에서 방향이 드러난다. 알려 준 목록은 `['a', 'c', 'b', 'a']`이고, 뒤집으면 a가 b를, b가 c를, c가 a를 import하는 순서가 된다."""),
    ("md", """## 3. 순환에 속한 간선 모두 찾기

`CycleError`는 순환을 하나만 알려 준다. 간선 `a → b`가 어떤 순환에 속하는 것은 b에서 import를 따라가 a에 닿을 수 있을 때다. 이 성질로 순환에 속한 간선을 모두 찾아 `(a, b)` 튜플을 정렬한 목록으로 돌려준다.

<details><summary>힌트</summary>

`reaches(graph, start, goal)`을 너비 우선 탐색으로 만들고, 모든 간선 `(a, b)`에 대해 `reaches(graph, b, a)`를 확인한다.

</details>"""),
    ("todo", """def reaches(graph, start, goal):
    return ...

def cycle_edges(graph):
    return ...""", """def reaches(graph, start, goal):
    seen, queue = {start}, deque([start])
    while queue:
        node = queue.popleft()
        if node == goal:
            return True
        for nxt in graph[node]:
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return False

def cycle_edges(graph):
    return sorted((a, b) for a in graph for b in graph[a] if reaches(graph, b, a))"""),
    ("run", """assert cycle_edges(GRAPH) == [("inventory", "ordering"), ("notification", "ordering"),
                             ("ordering", "inventory"), ("ordering", "notification")]
assert cycle_edges(FIXED) == []
assert cycle_edges({"a": ["b"], "b": ["c"], "c": ["a", "d"], "d": []}) == [("a", "b"), ("b", "c"), ("c", "a")]
print('통과')"""),
    ("sol", """책방 서비스 그래프의 순환 간선 네 개가 한 번에 나온다. `CycleError`를 고치고 다시 돌리는 일을 되풀이하지 않아도 된다. 간선마다 탐색하므로 큰 그래프에서는 강하게 연결된 요소(strongly connected component, 서로 오갈 수 있는 정점 묶음)를 한 번에 구하는 알고리즘이 더 빠르다. 이 과목과 dsa 10장은 그 알고리즘을 다루지 않는다."""),
    ("md", """## 4. 단계별 위상 정렬

순환이 없는 `graph`를 받아, `get_ready()`가 한 번에 내놓는 묶음을 정렬해 단계 목록으로 돌려준다. 넣은 순서가 달라도 결과가 같아야 한다.

<details><summary>힌트</summary>

`prepare()` 뒤에 `is_active()`가 참인 동안 `get_ready()` → `sorted` → `done(*묶음)`을 반복한다.

</details>"""),
    ("todo", """def layers(graph):
    return ...""", """def layers(graph):
    ts = TopologicalSorter(graph)
    ts.prepare()
    result = []
    while ts.is_active():
        ready = sorted(ts.get_ready())
        result.append(ready)
        ts.done(*ready)
    return result"""),
    ("run", """assert layers(FIXED) == [["catalog", "notification", "payment"], ["cart", "inventory"], ["ordering"]]
backward = {k: FIXED[k] for k in reversed(list(FIXED))}
assert layers(backward) == layers(FIXED)
assert layers({"web": ["api"], "api": ["db", "auth"], "auth": ["db"], "db": []}) == [["db"], ["auth"], ["api"], ["web"]]
print('통과')"""),
    ("sol", """묶음 안의 순서는 넣은 순서가 정하지만, 어느 모듈이 같은 묶음에 드는지는 그래프가 정한다. 그래서 묶음 안만 정렬하면 비교할 수 있는 결과가 된다."""),
    ("md", """## 5. 변경 파급 세기

`changed` 모듈을 바꿀 때 영향을 받을 수 있는 모듈(그 모듈에 직접 또는 거쳐서 의존하는 모듈)을 정렬한 목록으로 돌려준다. `changed` 자신은 넣지 않는다.

<details><summary>힌트</summary>

간선을 뒤집은 그래프를 만들고, `changed`에서 너비 우선 탐색으로 도달하는 모듈을 모은다.

</details>"""),
    ("todo", """def affected_by(graph, changed):
    return ...""", """def affected_by(graph, changed):
    rev = {name: [] for name in graph}
    for name, deps in graph.items():
        for dep in deps:
            rev[dep].append(name)
    seen, queue = {changed}, deque([changed])
    while queue:
        for user in rev[queue.popleft()]:
            if user not in seen:
                seen.add(user)
                queue.append(user)
    return sorted(seen - {changed})"""),
    ("run", """assert affected_by(GRAPH, "catalog") == ["cart", "inventory", "notification", "ordering"]
assert affected_by(FIXED, "catalog") == ["cart", "inventory", "ordering"]
assert affected_by(FIXED, "ordering") == []
assert [len(affected_by(GRAPH, n)) for n in GRAPH] == [4, 3, 2, 3, 2, 2]
print('통과')"""),
    ("sol", """고치기 전 그래프에서 notification은 catalog를 import하지 않지만 notification → ordering → inventory → catalog 경로로 영향권에 든다. 순환을 끊으며 notification → ordering 간선이 없어지자 이 경로도 사라졌다. 이 수는 그래프가 잡은 의존 안에서의 상한이다."""),
    ("md", """## 6. 팬인·팬아웃과 불안정성

모듈마다 `(Ca, Ce, I)`를 담은 딕셔너리를 돌려준다. Ca는 그 모듈을 직접 import하는 모듈 수(팬인), Ce는 그 모듈이 직접 import하는 모듈 수(팬아웃), I는 `Ce / (Ca + Ce)`를 소수 둘째 자리까지 반올림한 값이다. Ca와 Ce가 모두 0이면 I는 `None`이다. 그다음 import하는 쪽의 I가 import받는 쪽보다 작은 간선을 `(a, b)` 정렬 목록으로 돌려주는 `uphill`을 만든다.

<details><summary>힌트</summary>

Ca는 `sum(name in deps for deps in graph.values())`로 셀 수 있다. `uphill`에서 `None`인 모듈은 간선이 없으므로 비교할 일이 없다.

</details>"""),
    ("todo", """def instability(graph):
    return ...

def uphill(graph):
    return ...""", """def instability(graph):
    table = {}
    for name in graph:
        ca = sum(name in deps for deps in graph.values())
        ce = len(graph[name])
        table[name] = (ca, ce, None if ca + ce == 0 else round(ce / (ca + ce), 2))
    return table

def uphill(graph):
    table = instability(graph)
    return sorted((a, b) for a in graph for b in graph[a] if table[a][2] < table[b][2])"""),
    ("run", """t = instability(FIXED)
assert t["catalog"] == (2, 0, 0.0) and t["ordering"] == (0, 4, 1.0) and t["cart"] == (1, 1, 0.5)
assert instability(GRAPH)["ordering"] == (2, 4, 0.67)
assert instability({"solo": []}) == {"solo": (0, 0, None)}
assert uphill(FIXED) == [] and uphill(GRAPH) == [("notification", "ordering")]
print('통과')"""),
    ("sol", """고친 그래프에서는 모든 간선이 I가 같거나 작아지는 쪽으로 향한다. 이 점검은 간선 수만 보므로, 그 간선으로 함수만 부르는지 전역 데이터를 직접 쓰는지(5-3절)는 따로 살펴야 한다."""),
]
