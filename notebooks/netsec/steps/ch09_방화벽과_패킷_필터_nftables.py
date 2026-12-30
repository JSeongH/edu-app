CELLS = [
    ("md", """# 9장 실습 · 첫 일치 판정 필터 모형

이 노트북은 nftables 체인 하나를 Python 자료로 옮겨, 규칙을 위에서부터 보고 처음 맞은 규칙의 판정을 따르는 필터 모형을 만든다. 패킷은 실제로 보내지 않는다. 판정 결과를 9장 실험망에서 본 결과(성공, `Connection refused`, `timed out`)와 맞춰 본다.

규칙은 사전 하나다. `verdict`는 판정, `counter`는 카운터를 단 규칙인지를 뜻하고, 나머지 키는 모두 조건이다. 패킷도 사전이다.

| 규칙 키 | nftables 규칙 | 패킷이 맞는 조건 |
|---|---|---|
| `state` | `ct state established,related` | 패킷의 상태가 집합 안에 있다 |
| `iif` | `iif "lo"`, `iifname "veth-gw"` | 들어온 장치 이름이 같다 |
| `proto` | `ip protocol icmp`, `tcp …` | 프로토콜이 같다 |
| `dport` | `tcp dport 80` | 목적지 포트가 같다 |
| `saddr` | `ip saddr 192.168.50.0/24` | 출발지 주소가 그 망 안에 있다 |

다음 셀은 9-3절의 규칙 파일 `ruleset.nft`를 이 꼴로 옮긴 `RULESET`과 패킷을 만드는 함수 `pkt`를 준비한다."""),
    ("run", """import ipaddress

RULESET = [
    {"state": {"established", "related"}, "verdict": "accept"},   # 0
    {"state": {"invalid"}, "verdict": "drop"},                    # 1
    {"iif": "lo", "verdict": "accept"},                           # 2
    {"proto": "icmp", "verdict": "accept"},                       # 3
    {"proto": "tcp", "dport": 80, "verdict": "accept"},           # 4
    {"proto": "tcp", "dport": 8080, "counter": True, "verdict": "reject"},  # 5
]
POLICY = "drop"

def pkt(**fields):
    \"\"\"새 연결의 TCP 패킷을 기본으로 하고, 준 키만 바꾼다.\"\"\"
    p = {"state": "new", "iif": "eth0", "proto": "tcp", "saddr": "10.77.9.3"}
    p.update(fields)
    return p

print(len(RULESET), "개 규칙, 정책", POLICY)
print(pkt(dport=80))"""),
    ("md", """## 1. 규칙 하나에 패킷이 맞는가

`matches(rule, p)`는 규칙의 조건이 **모두** 맞으면 `True`를 돌려준다. `verdict`와 `counter`는 조건이 아니므로 건너뛴다. 규칙에 있는 조건 키가 패킷에 없으면(예: ICMP 패킷에는 `dport`가 없다) 맞지 않은 것으로 본다. 조건이 하나도 없는 규칙은 모든 패킷에 맞는다.

- `state`: `p["state"] in want`
- `saddr`: `ipaddress.ip_address(p["saddr"]) in ipaddress.ip_network(want)` (2장의 `ipaddress`)
- 나머지: `p[key] == want`

<details><summary>힌트</summary>

`for key, want in rule.items():`로 돌면서 맞지 않는 조건을 하나라도 만나면 바로 `return False`를 한다. 끝까지 돌았으면 `return True`다.

</details>"""),
    ("todo", """def matches(rule, p):
    ...""", """def matches(rule, p):
    for key, want in rule.items():
        if key in ("verdict", "counter"):
            continue
        if key not in p:
            return False
        if key == "state":
            if p["state"] not in want:
                return False
        elif key == "saddr":
            if ipaddress.ip_address(p["saddr"]) not in ipaddress.ip_network(want):
                return False
        elif p[key] != want:
            return False
    return True"""),
    ("run", """web = {"proto": "tcp", "dport": 80, "verdict": "accept"}
assert matches(web, pkt(dport=80)) is True
assert matches(web, pkt(dport=8080)) is False
assert matches(RULESET[0], pkt(dport=5432, state="related")) is True
assert matches(RULESET[0], pkt(dport=5432)) is False
lab = {"saddr": "10.77.9.0/28", "verdict": "accept"}
assert matches(lab, pkt(saddr="10.77.9.3")) is True
assert matches(lab, pkt(saddr="192.168.50.2")) is False
assert matches(web, {"state": "new", "iif": "eth0", "proto": "icmp", "saddr": "10.77.9.3"}) is False
assert matches({"verdict": "drop"}, pkt(dport=5432)) is True
print("통과")"""),
    ("sol", """nftables 규칙 한 줄에 조건을 여럿 적으면 모두 맞아야 판정이 실행된다. `tcp dport 80 accept`는 "프로토콜이 TCP이고 목적지 포트가 80"이다. ICMP 패킷에는 포트가 없으므로 이 규칙에 맞지 않는다. 조건 없이 판정만 있는 규칙(예: 9-8절의 `counter drop`)은 모든 패킷에 맞는다."""),
    ("md", """## 2. 첫 일치 판정

`evaluate(rules, policy, p)`는 규칙을 위에서부터 보고 처음 맞은 규칙의 `(판정, 규칙 번호)`를 돌려준다. 어느 규칙에도 맞지 않으면 `(policy, None)`이다. 9-6절에서 본 것처럼 `accept`, `drop`, `reject`는 모두 평가를 그 자리에서 끝낸다.

<details><summary>힌트</summary>

`for i, rule in enumerate(rules):` 안에서 `matches`가 참이면 바로 `return rule["verdict"], i`를 한다.

</details>"""),
    ("todo", """def evaluate(rules, policy, p):
    ...""", """def evaluate(rules, policy, p):
    for i, rule in enumerate(rules):
        if matches(rule, p):
            return rule["verdict"], i
    return policy, None"""),
    ("run", """assert evaluate(RULESET, POLICY, pkt(dport=80)) == ("accept", 4)
assert evaluate(RULESET, POLICY, pkt(dport=8080)) == ("reject", 5)
assert evaluate(RULESET, POLICY, pkt(dport=5432)) == ("drop", None)
assert evaluate(RULESET, POLICY, pkt(dport=5432, state="established")) == ("accept", 0)
assert evaluate(RULESET, POLICY, pkt(dport=5432, iif="lo")) == ("accept", 2)
assert evaluate(RULESET, POLICY, {"state": "new", "iif": "eth0", "proto": "icmp", "saddr": "10.77.9.3"}) == ("accept", 3)
assert evaluate([], "accept", pkt(dport=5432)) == ("accept", None)
print("통과")"""),
    ("sol", """5432번의 새 연결은 여섯 규칙 어디에도 맞지 않아 정책 `drop`으로 간다. 같은 5432번이라도 이미 맺어진 연결의 패킷은 0번 규칙에서 바로 통과한다. 상태 기반 필터는 이렇게 "새 연결을 받을지"만 포트별로 정하고, 그 뒤의 패킷은 상태 규칙 하나로 처리한다(9-4절)."""),
    ("md", """## 3. 클라이언트가 보는 모습

`client_view(verdict)`는 판정을 클라이언트의 `nc`가 보이는 결과로 바꾼다. 9-2절의 표와 9-4절의 실험을 따른다.

| 판정 | 돌려줄 문자열 |
|---|---|
| `accept` | `"succeeded"` |
| `reject` | `"Connection refused"` |
| `drop` | `"timed out"` |

<details><summary>힌트</summary>

사전 하나를 만들어 `return VIEW[verdict]`로 끝낼 수 있다.

</details>"""),
    ("todo", """def client_view(verdict):
    ...""", """def client_view(verdict):
    return {"accept": "succeeded", "reject": "Connection refused", "drop": "timed out"}[verdict]"""),
    ("run", """seen = [client_view(evaluate(RULESET, POLICY, pkt(dport=d))[0]) for d in (80, 8080, 5432)]
assert seen == ["succeeded", "Connection refused", "timed out"], seen
print(seen)
print("통과")"""),
    ("sol", """세 결과는 9-4절 실험의 `nc` 출력 세 줄과 같다. `reject with tcp reset`은 RST를 돌려줘 닫힌 포트처럼 바로 실패하게 하고, `drop`은 아무 답도 하지 않아 클라이언트가 `-w 2`의 2초를 기다리게 한다. 둘 다 막지만, 바깥에서 보면 "닫힘"과 "응답 없음"으로 다르게 보인다."""),
    ("md", """## 4. 카운터 세기

`count_hits(rules, policy, packets)`는 패킷 목록을 차례로 판정하고, 규칙마다 맞은 패킷 수를 센 목록을 돌려준다. 목록 길이는 `len(rules) + 1`이고, 마지막 칸은 정책으로 간 패킷 수다. nftables는 `counter`를 단 규칙에만 수를 보여 주지만, 모형은 모든 규칙을 센다.

<details><summary>힌트</summary>

`counts = [0] * (len(rules) + 1)`로 시작한다. `evaluate`가 준 번호가 `None`이면 `counts[-1]`을 늘린다.

</details>"""),
    ("todo", """def count_hits(rules, policy, packets):
    ...""", """def count_hits(rules, policy, packets):
    counts = [0] * (len(rules) + 1)
    for p in packets:
        _, i = evaluate(rules, policy, p)
        counts[-1 if i is None else i] += 1
    return counts"""),
    ("run", """# 9-4절과 9-5절: 8080번에 한 번씩 두 번 접속, 9-5절의 5432번은 SYN이 재전송되어 두 개
syns = [pkt(dport=8080, sport=s) for s in (50000, 40080)] + [pkt(dport=5432, sport=40432)] * 2
counts = count_hits(RULESET, POLICY, syns)
assert len(counts) == len(RULESET) + 1
assert counts[5] == 2, counts
assert counts[-1] == 2, counts
assert sum(counts) == len(syns)
print(counts)
print("통과")"""),
    ("sol", """5번 규칙(8080번 `reject`)의 2는 9-5절의 `counter packets 2`와 같다. 정책으로 간 5432번 패킷 2개는 nftables에서는 세지 않았다. 정책은 카운터를 달 규칙이 아니기 때문이다. 버린 것도 세려면 9-8절처럼 체인 끝에 `counter drop` 규칙을 둔다."""),
    ("md", """## 5. insert와 add: 넣는 자리

`insert_rule(rules, rule)`은 규칙을 맨 앞에 넣은 **새 목록**을, `add_rule(rules, rule)`은 맨 뒤에 넣은 **새 목록**을 돌려준다. 받은 목록은 바꾸지 않는다. nft(8) 매뉴얼에서 `add`는 체인 끝에 붙이고 `insert`는 체인 앞에 넣는다.

<details><summary>힌트</summary>

`[rule] + rules`와 `rules + [rule]`은 모두 새 목록을 만든다. `rules.append`나 `rules.insert`는 받은 목록을 바꾸므로 쓰지 않는다.

</details>"""),
    ("todo", """def insert_rule(rules, rule):
    ...

def add_rule(rules, rule):
    ...""", """def insert_rule(rules, rule):
    return [rule] + rules

def add_rule(rules, rule):
    return rules + [rule]"""),
    ("run", """block80 = {"proto": "tcp", "dport": 80, "verdict": "drop"}
front = insert_rule(RULESET, block80)
back = add_rule(RULESET, block80)
assert len(RULESET) == 6 and len(front) == len(back) == 7
assert evaluate(front, POLICY, pkt(dport=80)) == ("drop", 0)
assert evaluate(front, POLICY, pkt(dport=80, state="established")) == ("drop", 0)
assert evaluate(back, POLICY, pkt(dport=80)) == ("accept", 4)
print("통과")"""),
    ("sol", """같은 `tcp dport 80 drop`이라도 맨 앞에 넣으면 상태 규칙보다 먼저 맞아 이미 맺어진 80번 연결까지 끊는다(9-6절). 맨 뒤에 붙이면 80번 패킷은 앞의 `accept`에서 이미 끝나므로 이 규칙에 닿지 않는다. 규칙을 고칠 때는 내용만큼 자리가 중요하다."""),
    ("md", """## 6. 패킷이 지나는 훅

`hook_of(p, local_addrs)`는 패킷이 처음 지나는 필터 훅 이름을 돌려준다. 9장 핵심 그림을 따른다. 패킷의 `dir`이 `"out"`이면 이 컴퓨터의 프로세스가 보내는 패킷이다. `"in"`이면 들어온 패킷이고, 목적지 `daddr`가 `local_addrs` 안에 있는지로 갈린다.

| 패킷 | 훅 |
|---|---|
| 프로세스가 보냄(`dir == "out"`) | `"output"` |
| 들어옴, 목적지가 이 컴퓨터 | `"input"` |
| 들어옴, 목적지가 다른 컴퓨터 | `"forward"` |

<details><summary>힌트</summary>

`if` 두 개로 끝난다. `dir`을 먼저 본다.

</details>"""),
    ("todo", """def hook_of(p, local_addrs):
    ...""", """def hook_of(p, local_addrs):
    if p["dir"] == "out":
        return "output"
    if p["daddr"] in local_addrs:
        return "input"
    return "forward\""""),
    ("run", """GW_ADDRS = {"127.0.0.1", "10.77.9.4", "192.168.50.1", "172.16.9.1"}
assert hook_of({"dir": "in", "daddr": "10.77.9.4"}, GW_ADDRS) == "input"
assert hook_of({"dir": "in", "daddr": "192.168.50.2"}, GW_ADDRS) == "forward"
assert hook_of({"dir": "in", "daddr": "10.77.9.2"}, GW_ADDRS) == "forward"
assert hook_of({"dir": "out", "daddr": "10.77.9.2"}, GW_ADDRS) == "output"
print("통과")"""),
    ("sol", """`outside`가 `192.168.50.2`로 보낸 패킷은 `gw`에 들어오지만 목적지가 `gw`가 아니므로 forward 훅을 지난다. 그래서 `gw`의 input 체인에 규칙을 넣어도 이 연결은 막히지 않는다. 지나가는 연결을 거르려면 forward 체인에 규칙을 건다(9-8절)."""),
    ("md", """## 7. 게이트웨이의 forward 규칙 만들기

`GW_FWD`에 `gw`의 forward 체인 규칙 목록을 만든다. 정책은 `drop`이다. 아래 다섯 패킷의 판정이 표와 같아야 한다. `gw`의 안쪽 장치는 `veth-gw`(사설망 `inside` 쪽), 다른 망 `outside` 쪽 장치는 `veth-gw2`, 실험망 쪽은 `eth0`이다.

| 패킷 | 판정 |
|---|---|
| `outside`가 `inside`의 8000번에 새로 연결 | `drop` |
| `inside`가 서버의 80번에 새로 연결 | `accept` |
| 서버가 `inside`에 보내는 응답(established) | `accept` |
| `outside`가 보내는 응답(established) | `accept` |
| `inside`에서 온 invalid 패킷 | `drop` |

<details><summary>힌트</summary>

규칙 세 개면 된다. 상태 규칙 둘을 장치 규칙보다 앞에 둔다. 장치 규칙을 맨 앞에 두면 마지막 줄의 invalid 패킷이 통과한다.

</details>"""),
    ("todo", """GW_FWD = ...""", """GW_FWD = [
    {"state": {"established", "related"}, "verdict": "accept"},
    {"state": {"invalid"}, "verdict": "drop"},
    {"iif": "veth-gw", "verdict": "accept"},
]"""),
    ("run", """cases = [
    (pkt(iif="veth-gw2", saddr="172.16.9.2", dport=8000), "drop"),
    (pkt(iif="veth-gw", saddr="192.168.50.2", dport=80), "accept"),
    (pkt(iif="eth0", saddr="10.77.9.2", dport=40052, state="established"), "accept"),
    (pkt(iif="veth-gw2", saddr="172.16.9.2", dport=40053, state="established"), "accept"),
    (pkt(iif="veth-gw", saddr="192.168.50.2", dport=80, state="invalid"), "drop"),
]
assert isinstance(GW_FWD, list) and all("verdict" in r for r in GW_FWD)
for p, want in cases:
    got = evaluate(GW_FWD, "drop", p)[0]
    assert got == want, (p, got, want)
print("통과")"""),
    ("sol", """9-8절의 `forward.nft`와 같은 순서다. 맺어진 연결의 응답은 어느 장치로 들어오든 첫 규칙에서 통과한다. 새 연결은 `veth-gw`로 들어온 것만 받으므로 `outside`가 먼저 여는 연결은 정책으로 버려진다. 마스커레이드를 켰다고 이런 연결이 막히지는 않으므로(2장, 9-7절) 막는 일은 이 규칙이 맡는다."""),
]
