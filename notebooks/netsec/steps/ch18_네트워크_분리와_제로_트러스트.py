CELLS = [
    ("md", """# 18장 실습 · 구역 정책과 서비스 인증 판정

18장의 구역 구성을 데이터로 옮겨, 누가 누구에게 닿는지와 정책 위반 경로를 계산한다. 마지막에는 상호 TLS와 허용 목록의 판정을 흉내 낸다. 실험망, Docker, 네트워크 접속은 쓰지 않는다. 표준 라이브러리만 쓴다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """from collections import deque

# 18-3절의 compose.yaml: 컨테이너가 붙은 구역
ATTACH = {
    'client': {'front'},
    'web': {'front', 'app'},
    'batch': {'app'},
    'rogue': {'app'},
    'api': {'app', 'data'},
    'db': {'data'},
}
# 18-4절의 구역 사이 허용 흐름(새 연결을 여는 방향)
FLOWS = {'internet': ['front'], 'front': ['app'], 'app': ['data']}
print('준비 완료')"""),
    ("md", """## 1. 두 컨테이너는 서로 닿을까

같은 구역을 하나라도 함께 쓰면 서로 닿는다(경로가 있다). `ATTACH`로 판정한다.

<details><summary>힌트</summary>

두 집합의 교집합 `ATTACH[a] & ATTACH[b]`가 비어 있지 않은지 본다.

</details>"""),
    ("todo", """def can_reach(a, b, attach=ATTACH):
    return ...""", """def can_reach(a, b, attach=ATTACH):
    return bool(attach[a] & attach[b])"""),
    ("run", """assert can_reach('client', 'web') is True
assert can_reach('client', 'api') is False
assert can_reach('web', 'db') is False
assert can_reach('api', 'db') is True
assert can_reach('rogue', 'api') is True
print('통과')"""),
    ("sol", """18-3절과 18-5절의 실험 결과와 같다. `rogue`가 `api`에 닿는 것은 망 분리의 문제가 아니라 같은 구역 안이기 때문이다."""),
    ("md", """## 2. 한 구역에서 도달할 수 있는 구역

`flows`를 따라 `start`에서 새 연결을 열어 갈 수 있는 구역을 모두 담은 집합을 반환한다. 시작 구역도 포함한다.

<details><summary>힌트</summary>

`deque`로 너비 우선 탐색을 하고, 본 구역을 `seen` 집합에 넣는다.

</details>"""),
    ("todo", """def reachable(flows, start):
    seen = {start}
    ...
    return seen""", """def reachable(flows, start):
    seen = {start}
    queue = deque([start])
    while queue:
        zone = queue.popleft()
        for nxt in flows.get(zone, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen"""),
    ("run", """assert reachable(FLOWS, 'internet') == {'internet', 'front', 'app', 'data'}
assert reachable(FLOWS, 'data') == {'data'}
assert reachable({'a': ['b'], 'b': ['a']}, 'a') == {'a', 'b'}
print('통과')"""),
    ("sol", """간선 방향 때문에 `data`에서는 어디로도 새 연결을 열 수 없다. 서로 가리키는 간선이 있어도 `seen`으로 무한 반복을 막는다."""),
    ("md", """## 3. 가장 짧은 경로와 거치는 횟수

`start`에서 `goal`까지 간선 수가 가장 적은 경로를 구역 이름 목록으로 반환한다. 길이 없으면 `None`을 반환한다. `hops`는 그 경로의 간선 수를 반환하고, 길이 없으면 `None`이다.

<details><summary>힌트</summary>

너비 우선 탐색에서 각 구역에 처음 도착한 앞 구역을 `prev`에 적고, 끝에서 거꾸로 따라간다.

</details>"""),
    ("todo", """def shortest_path(flows, start, goal):
    ...


def hops(flows, start, goal):
    ...""", """def shortest_path(flows, start, goal):
    prev = {start: None}
    queue = deque([start])
    while queue:
        zone = queue.popleft()
        for nxt in flows.get(zone, []):
            if nxt not in prev:
                prev[nxt] = zone
                queue.append(nxt)
    if goal not in prev:
        return None
    path, zone = [], goal
    while zone is not None:
        path.append(zone)
        zone = prev[zone]
    return path[::-1]


def hops(flows, start, goal):
    path = shortest_path(flows, start, goal)
    return None if path is None else len(path) - 1"""),
    ("run", """assert shortest_path(FLOWS, 'internet', 'data') == ['internet', 'front', 'app', 'data']
assert hops(FLOWS, 'internet', 'data') == 3
mistake = {**FLOWS, 'front': ['app', 'data']}
assert shortest_path(mistake, 'internet', 'data') == ['internet', 'front', 'data']
assert hops(mistake, 'internet', 'data') == 2
assert shortest_path(FLOWS, 'data', 'internet') is None and hops(FLOWS, 'data', 'internet') is None
assert hops(FLOWS, 'app', 'app') == 0
print('통과')"""),
    ("sol", """잘못된 허용 하나로 바깥에서 데이터 구역까지 거치는 횟수가 3에서 2로 줄었다. "바깥에서 데이터까지 최소 3번은 거쳐야 한다" 같은 정책을 `hops`로 검사할 수 있다."""),
    ("md", """## 4. 보호 구역을 직접 부르는 위반 찾기

`protected` 구역으로 직접 새 연결을 여는 구역 가운데 `allowed_callers`에 없는 것을 정렬한 목록으로 반환한다.

<details><summary>힌트</summary>

`flows.items()`를 돌며 `protected in outs`이고 허용 목록에 없는 구역만 고른다.

</details>"""),
    ("todo", """def violations(flows, protected, allowed_callers):
    return ...""", """def violations(flows, protected, allowed_callers):
    return sorted(z for z, outs in flows.items() if protected in outs and z not in allowed_callers)"""),
    ("run", """assert violations(FLOWS, 'data', {'app'}) == []
mistake = {**FLOWS, 'front': ['app', 'data'], 'office': ['data']}
assert violations(mistake, 'data', {'app'}) == ['front', 'office']
assert violations(mistake, 'data', {'app', 'office'}) == ['front']
print('통과')"""),
    ("sol", """규칙을 바꿀 때마다 이 검사를 돌리면 18-4절 같은 실수를 배포 전에 찾는다. 허용 목록 자체가 맞는지는 사람이 정한다."""),
    ("md", """## 5. 상호 TLS와 허용 목록 판정

`api`가 요청을 받았을 때의 판정을 흉내 낸다. `cert`는 클라이언트가 낸 인증서 정보 사전이거나, 인증서를 내지 않았으면 `None`이다. 사전에는 `'cn'`(이름)과 `'issuer'`(서명한 CA)가 있다. 아래 순서로 문자열을 반환한다.

1. 인증서가 없거나 `issuer`가 `trusted_ca`가 아니면 `'tls-fail'`
2. `cn`이 `allowed`에 없으면 `'403'`
3. 그 밖에는 `'200'`

<details><summary>힌트</summary>

인증(1번)을 먼저 판정하고, 통과한 경우에만 권한(2번)을 본다.

</details>"""),
    ("todo", """def decide(cert, trusted_ca='ch18 lab CA', allowed=frozenset({'web'})):
    ...""", """def decide(cert, trusted_ca='ch18 lab CA', allowed=frozenset({'web'})):
    if cert is None or cert.get('issuer') != trusted_ca:
        return 'tls-fail'
    if cert['cn'] not in allowed:
        return '403'
    return '200'"""),
    ("run", """assert decide(None) == 'tls-fail'
assert decide({'cn': 'web', 'issuer': 'ch18 lab CA'}) == '200'
assert decide({'cn': 'batch', 'issuer': 'ch18 lab CA'}) == '403'
assert decide({'cn': 'web', 'issuer': 'someone else'}) == 'tls-fail'
assert decide({'cn': 'batch', 'issuer': 'ch18 lab CA'}, allowed={'web', 'batch'}) == '200'
print('통과')"""),
    ("sol", """`rogue`(인증서 없음), `web`, `batch`의 실험 결과(TLS 거절, 200, 403)와 같다. 다른 CA가 서명한 `web` 인증서는 이름이 같아도 TLS에서 거절된다. 이름은 믿을 수 있는 CA가 확인해 주었을 때만 의미가 있다."""),
]
