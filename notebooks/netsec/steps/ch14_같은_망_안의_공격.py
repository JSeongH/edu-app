CELLS = [
    ("md", """# 14장 실습 · ARP 위장 탐지와 DNS 응답 받아들이기

원고 14장에서 본 규칙을 Python으로 옮긴다. Docker 없이 Python 3.12 표준 라이브러리만 쓴다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다. 모든 MAC과 IP는 실험망에서 쓰던 값이다."""),
    ("run", """# 준비: 실험망에서 쓴 주소
SERVER, CLIENT, ATTACKER = "10.77.14.2", "10.77.14.3", "10.77.14.4"
SRV_MAC, ATK_MAC = "02:00:0a:4d:0e:02", "02:00:0a:4d:0e:04"
print("준비 완료")"""),

    ("md", """## 1. ARP 표 갱신

ARP 표(`cache`)에 받은 응답의 `(ip, mac)`을 넣는다. 확인 없이 그대로 덮어쓴다(14-2절). 돌려주는 값은 없다.

<details><summary>힌트</summary>

사전에 대입하면 같은 키의 옛 값이 새 값으로 바뀐다.

</details>"""),
    ("todo", """def update(cache, ip, mac):
    ...""", """def update(cache, ip, mac):
    cache[ip] = mac"""),
    ("run", """c = {SERVER: SRV_MAC}
update(c, SERVER, ATK_MAC)
assert c[SERVER] == ATK_MAC, "옛 MAC을 새 MAC이 대신해야 한다"
update(c, CLIENT, "02:00:0a:4d:0e:03")
assert c[CLIENT] == "02:00:0a:4d:0e:03"
print("통과")"""),
    ("sol", """RFC 826에는 출처를 확인하는 단계가 없어, 거짓 응답도 이렇게 그대로 표에 들어간다."""),

    ("md", """## 2. MAC 바뀜 탐지

`(ip, mac)` 기록을 순서대로 받아, 같은 IP의 MAC이 앞과 달라지는 순간을 `(ip, 옛 MAC, 새 MAC)`으로 모은 목록을 돌려준다(14-8절). 처음 보는 IP나 같은 MAC이 다시 온 것은 경고하지 않는다.

<details><summary>힌트</summary>

IP마다 마지막으로 본 MAC을 사전에 적어 두고, 다음에 다른 MAC이 오면 모은다.

</details>"""),
    ("todo", """def detect(records):
    ...""", """def detect(records):
    seen, alerts = {}, []
    for ip, mac in records:
        if ip in seen and seen[ip] != mac:
            alerts.append((ip, seen[ip], mac))
        seen[ip] = mac
    return alerts"""),
    ("run", """log = [(SERVER, SRV_MAC), (SERVER, SRV_MAC), (SERVER, ATK_MAC)]
assert detect(log) == [(SERVER, SRV_MAC, ATK_MAC)]
assert detect([(SERVER, SRV_MAC)]) == []
print("통과")"""),
    ("sol", """같은 MAC이 다시 온 가운데 줄은 경고하지 않는다. ARP 위장은 "MAC이 바뀌는" 사건이기 때문이다."""),

    ("md", """## 3. 여러 IP 동시 감시

`detect`를 써서, 한 번이라도 MAC이 바뀐 IP들의 집합(`set`)을 돌려준다. 여러 IP가 섞여 들어와도 IP마다 따로 본다.

<details><summary>힌트</summary>

`detect`가 돌려준 목록에서 IP만 모은다.

</details>"""),
    ("todo", """def suspects(records):
    ...""", """def suspects(records):
    return {ip for ip, _old, _new in detect(records)}"""),
    ("run", """log = [(SERVER, SRV_MAC), (CLIENT, "02:00:0a:4d:0e:03"),
       (SERVER, ATK_MAC), (CLIENT, "02:00:0a:4d:0e:03")]
assert suspects(log) == {SERVER}
print("통과")"""),
    ("sol", """CLIENT는 같은 MAC만 두 번 왔으므로 의심 대상이 아니다. SERVER만 MAC이 바뀌어 집합에 들어간다."""),

    ("md", """## 4. 정적 항목 보호

고정한 주소(`static` 집합)는 바꾸지 않는다(14-8절의 정적 ARP). 고정한 IP를 다른 MAC으로 바꾸려는 시도가 오면 `"경고"`를 돌려주고 표는 그대로 둔다. 고정하지 않은 IP는 넣고 `None`을 돌려준다.

<details><summary>힌트</summary>

`ip`가 `static`에 있고 넣으려는 MAC이 지금 값과 다르면 바꾸지 말고 `"경고"`를 돌려준다.

</details>"""),
    ("todo", """def update_guarded(cache, static, ip, mac):
    ...""", """def update_guarded(cache, static, ip, mac):
    if ip in static and cache.get(ip) != mac:
        return "경고"
    cache[ip] = mac
    return None"""),
    ("run", """c = {SERVER: SRV_MAC}
assert update_guarded(c, {SERVER}, SERVER, ATK_MAC) == "경고"
assert c[SERVER] == SRV_MAC, "고정한 주소는 바뀌면 안 된다"
assert update_guarded(c, {SERVER}, CLIENT, "02:00:0a:4d:0e:03") is None
assert c[CLIENT] == "02:00:0a:4d:0e:03"
print("통과")"""),
    ("sol", """고정한 SERVER는 거짓 응답을 받아도 MAC이 그대로다. 대신 바꾸려는 시도를 경고로 알린다."""),

    ("md", """## 5. DNS 응답 받아들이기

리졸버는 보낸 질의(`pending`)와 네 값이 모두 맞는 응답만 받아들인다(14-7절). 질문 이름(`qname`), 질의 ID(`txid`), 응답 출발 주소(`src`가 `pending`의 `server`와 같다), 도착 포트(`dport`가 `pending`의 `port`와 같다)다. 조건을 다 맞추면 `True`, 하나라도 다르면 `False`를 돌려준다.

<details><summary>힌트</summary>

네 비교를 모두 `and`로 잇는다.

</details>"""),
    ("todo", """def accepts(pending, resp):
    ...""", """def accepts(pending, resp):
    return (resp["qname"] == pending["qname"] and resp["txid"] == pending["txid"]
            and resp["src"] == pending["server"] and resp["dport"] == pending["port"])"""),
    ("run", """pending = {"qname": "www.lab.test", "txid": 0x1a2b, "server": SERVER, "port": 53000}
good = {"qname": "www.lab.test", "txid": 0x1a2b, "src": SERVER, "dport": 53000, "answer": ATTACKER}
bad_id = {**good, "txid": 0x0000}
assert accepts(pending, good) is True
assert accepts(pending, bad_id) is False
print("통과")"""),
    ("sol", """질의 ID 하나만 틀려도 받지 않는다. 그래서 off-path 공격자는 ID와 포트를 맞혀야 한다."""),

    ("md", """## 6. 첫 응답 우선

응답들을 순서대로 보며, `accepts`를 통과하는 **첫** 응답의 `answer`를 돌려준다(14-7절). 통과하는 응답이 없으면 `None`을 돌려준다. 가짜가 먼저 오면 가짜가 뽑힌다.

<details><summary>힌트</summary>

앞에서부터 돌며 처음 통과하는 응답에서 바로 돌려준다.

</details>"""),
    ("todo", """def resolve(pending, responses):
    ...""", """def resolve(pending, responses):
    for resp in responses:
        if accepts(pending, resp):
            return resp["answer"]
    return None"""),
    ("run", """pending = {"qname": "www.lab.test", "txid": 0x1a2b, "server": SERVER, "port": 53000}
spoof = {"qname": "www.lab.test", "txid": 0x1a2b, "src": SERVER, "dport": 53000, "answer": ATTACKER}
real = {"qname": "www.lab.test", "txid": 0x1a2b, "src": SERVER, "dport": 53000, "answer": SERVER}
assert resolve(pending, [spoof, real]) == ATTACKER
assert resolve(pending, [real, spoof]) == SERVER
assert resolve(pending, [{**spoof, "txid": 0}]) is None
print("통과")"""),
    ("sol", """먼저 도착한 응답이 이긴다. 경로에 선 공격자는 진짜 서버보다 먼저 답해 가짜 IP를 심는다."""),

    ("md", """## 마무리

여섯 함수가 모두 통과하면, 14장의 공격(ARP 표 갱신, DNS 첫 응답 수락)과 방어(MAC 바뀜 탐지, 정적 항목 보호)를 코드로 확인한 것이다. 커널을 재시작하고 위에서부터 전체 실행해 본다."""),
]
