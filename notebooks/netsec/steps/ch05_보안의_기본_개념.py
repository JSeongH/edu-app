CELLS = [
    ("md", """# 5장 실습 · 위협 모델과 공격 표면

5장 실험망의 결과를 데이터로 옮겨 판단 규칙을 함수로 만든다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 점검 셀이 `통과`를 찍으면 다음 문제로 간다. 표준 라이브러리만 쓰고 네트워크에 접속하지 않는다. 마지막에 커널을 재시작해 처음부터 모두 실행해 본다."""),
    ("run", """CAP_BITS = {
    0: "CHOWN", 1: "DAC_OVERRIDE", 3: "FOWNER", 4: "FSETID", 5: "KILL",
    6: "SETGID", 7: "SETUID", 8: "SETPCAP", 10: "NET_BIND_SERVICE",
    12: "NET_ADMIN", 13: "NET_RAW", 18: "SYS_CHROOT", 21: "SYS_ADMIN",
    27: "MKNOD", 29: "AUDIT_WRITE", 31: "SETFCAP",
}
MODEL = [
    {"asset": "로그인 비밀번호", "threat": "경로 위에서 엿보기", "stride": "I", "controls": ["TLS"]},
    {"asset": "게시판 글", "threat": "남의 글 바꾸기", "stride": "T", "controls": ["접근 제어", "변경 로그"]},
    {"asset": "웹 서비스", "threat": "요청 쏟아붓기", "stride": "D", "controls": []},
    {"asset": "관리 화면", "threat": "일반 사용자가 들어오기", "stride": "E", "controls": ["127.0.0.1에만 열기"]},
]
print("준비 완료")"""),
    ("md", """## 1. 사고가 해친 성질

사고 하나를 사전으로 받는다. `read_by_outsider`(남이 읽었다), `modified`(남이 바꿨다), `unavailable`(정당한 사용자가 쓰지 못했다)가 참이면 각각 `"C"`, `"I"`, `"A"`를 그 순서대로 목록에 넣어 돌려준다.

<details><summary>힌트</summary>

세 조건을 C, I, A 순서로 하나씩 검사해 목록에 더한다. 하나의 사고가 둘 이상을 해칠 수 있다.

</details>"""),
    ("todo", """def harmed(event):
    return ...""", """def harmed(event):
    out = []
    if event.get("read_by_outsider"):
        out.append("C")
    if event.get("modified"):
        out.append("I")
    if event.get("unavailable"):
        out.append("A")
    return out"""),
    ("run", """assert harmed({"read_by_outsider": True}) == ["C"]
assert harmed({"modified": True, "unavailable": True}) == ["I", "A"]
assert harmed({}) == []
print("통과")"""),
    ("sol", """남이 읽으면 기밀성, 남이 바꾸면 무결성, 정당한 사용자가 쓰지 못하면 가용성이다(5-2절). 디스크를 지우는 공격처럼 무결성과 가용성을 함께 해치는 사고도 있다."""),
    ("md", """## 2. 대책이 빈 줄 찾기

위협 모델 표(`MODEL`)에서 `controls`가 빈 줄의 `(asset, threat)` 튜플 목록을 표의 순서대로 돌려준다.

<details><summary>힌트</summary>

빈 목록은 거짓으로 평가된다. `if not row["controls"]`를 쓴다.

</details>"""),
    ("todo", """def missing_controls(model):
    return ...""", """def missing_controls(model):
    return [(r["asset"], r["threat"]) for r in model if not r["controls"]]"""),
    ("run", """assert missing_controls(MODEL) == [("웹 서비스", "요청 쏟아붓기")]
assert missing_controls(MODEL[:2]) == []
print("통과")"""),
    ("sol", """대책 칸이 빈 줄이 위협 모델의 셋째 질문("그것에 대해 무엇을 할 것인가?")에서 먼저 채울 곳이다. 웹 서비스의 가용성 위협에는 15장의 속도 제한이 들어갈 수 있다."""),
    ("md", """## 3. 아직 묻지 않은 STRIDE 범주

표에 한 번도 나오지 않은 STRIDE 글자를 `"STRIDE"` 순서대로 이은 문자열로 돌려준다.

<details><summary>힌트</summary>

먼저 표에 나온 글자의 집합을 만들고, `"STRIDE"`를 한 글자씩 돌며 집합에 없는 것만 남긴다. 집합을 그대로 정렬하면 순서가 `"STRIDE"`와 달라진다.

</details>"""),
    ("todo", """def missing_stride(model):
    return ...""", """def missing_stride(model):
    seen = {r["stride"] for r in model}
    return "".join(c for c in "STRIDE" if c not in seen)"""),
    ("run", """assert missing_stride(MODEL) == "SR"
assert missing_stride([]) == "STRIDE"
assert missing_stride([{"stride": c} for c in "STRIDE"]) == ""
print("통과")"""),
    ("sol", """빠진 글자는 위협이 없다는 뜻이 아니라 아직 묻지 않았다는 뜻이다(5-3절). 위장(S)과 부인(R)을 따로 생각해 표에 줄을 더한다."""),
    ("md", """## 4. 바깥에서 닿는 포트

`ss`에서 꺼낸 듣는 주소 목록을 받아 다른 컴퓨터에서 연결할 수 있는 포트를 오름차순 정수 목록으로 돌려준다. `127.`로 시작하는 주소(자기 자신, Docker 내장 DNS `127.0.0.11` 포함)는 뺀다.

<details><summary>힌트</summary>

`addr.rsplit(":", 1)`로 주소와 포트를 나눈다. 포트는 `int`로 바꾼다.

</details>"""),
    ("todo", """def exposed(listening):
    return ...""", """def exposed(listening):
    ports = set()
    for addr in listening:
        host, port = addr.rsplit(":", 1)
        if not host.startswith("127."):
            ports.add(int(port))
    return sorted(ports)"""),
    ("run", """assert exposed(["0.0.0.0:5000", "0.0.0.0:8080", "127.0.0.1:9000"]) == [5000, 8080]
assert exposed(["127.0.0.11:44385", "0.0.0.0:22", "10.77.5.2:443"]) == [22, 443]
assert exposed(["127.0.0.1:6379"]) == []
print("통과")"""),
    ("sol", """듣는 주소가 `0.0.0.0`이거나 그 컴퓨터의 망 주소면 바깥에서 닿고, `127.0.0.1`이면 `127.0.0.1`로 온 연결만 받아 다른 컴퓨터는 닿을 수 없다(5-4절). 예상과 실제 접속 시험 결과가 다르면 둘 중 하나를 잘못 안 것이다."""),
    ("md", """## 5. CapEff 풀기

`CapEff`의 16진수 문자열을 받아 켜진 비트의 능력 이름 목록을 비트 번호 순서로 돌려준다. 이름은 위 준비 셀의 `CAP_BITS`에서 찾고, 표에 없는 비트는 무시한다.

<details><summary>힌트</summary>

`int(hex_str, 16)`으로 정수로 바꾸고 `value >> bit & 1`로 비트를 검사한다.

</details>"""),
    ("todo", """def decode(capeff_hex):
    return ...""", """def decode(capeff_hex):
    value = int(capeff_hex, 16)
    return [name for bit, name in sorted(CAP_BITS.items()) if value >> bit & 1]"""),
    ("run", """assert len(decode("00000000a80425fb")) == 14
assert decode("0000000000003000") == ["NET_ADMIN", "NET_RAW"]
assert decode("0000000000000000") == []
print("통과")"""),
    ("sol", """기본 Docker 컨테이너의 `a80425fb`에는 14개 능력이 켜져 있고, 그중 `NET_RAW`가 있어 PACKET 소켓을 열 수 있다(5-6절)."""),
    ("md", """## 6. 남는 능력 찾기

서비스에 필요한 능력 집합 `needed`와 실제 `CapEff` 값을 받아, 실제로는 있는데 필요 없는 능력 이름을 비트 번호 순서로 돌려준다. 최소 권한이라면 빈 목록이어야 한다.

<details><summary>힌트</summary>

5번의 `decode` 결과에서 `needed`에 없는 이름만 남긴다.

</details>"""),
    ("todo", """def excess(capeff_hex, needed):
    return ...""", """def excess(capeff_hex, needed):
    return [name for name in decode(capeff_hex) if name not in needed]"""),
    ("run", """assert excess("0000000000001000", {"NET_ADMIN"}) == []
assert excess("0000000000003000", {"NET_ADMIN"}) == ["NET_RAW"]
assert "NET_RAW" in excess("00000000a80425fb", {"NET_BIND_SERVICE"})
print("통과")"""),
    ("sol", """9장 방화벽 서버처럼 `NET_ADMIN`만 필요하면 `cap_drop: [ALL]`과 `cap_add: [NET_ADMIN]`을 함께 써서 `0000000000001000`을 만든다. 필요한 것만 남기는 것이 최소 권한이다."""),
    ("md", """## 7. 겹 하나에만 기대는 공격 경로

겹 이름 → 막는 공격 집합의 사전 `layers`와 공격 목록 `attacks`를 받아, **정확히 한 겹만** 막는 공격을 `(공격, 겹 이름)` 튜플 목록으로 공격 목록 순서대로 돌려준다.

<details><summary>힌트</summary>

공격마다 그것을 막는 겹 이름을 모두 모은다. 모은 개수가 1일 때만 결과에 넣는다.

</details>"""),
    ("todo", """def single_layer(layers, attacks):
    return ...""", """def single_layer(layers, attacks):
    out = []
    for a in attacks:
        names = [n for n, blocked in layers.items() if a in blocked]
        if len(names) == 1:
            out.append((a, names[0]))
    return out"""),
    ("run", """LAYERS = {
    "방화벽": {"바깥에서 5000번 접속"},
    "듣는 주소": {"바깥에서 9000번 접속"},
    "로그인": {"바깥에서 9000번 접속", "남의 글 바꾸기"},
    "최소 권한": {"뚫린 뒤 패킷 잡기"},
}
ATTACKS = ["바깥에서 5000번 접속", "바깥에서 9000번 접속", "남의 글 바꾸기", "뚫린 뒤 패킷 잡기"]
assert single_layer(LAYERS, ATTACKS) == [
    ("바깥에서 5000번 접속", "방화벽"), ("남의 글 바꾸기", "로그인"), ("뚫린 뒤 패킷 잡기", "최소 권한")]
assert single_layer({"A": {"x"}, "B": {"x"}}, ["x", "y"]) == []
print("통과")"""),
    ("sol", """막는 겹이 하나뿐인 경로는 그 겹이 실수로 비면 바로 뚫린다(5-7절). 이런 경로에 겹을 하나 더하거나, 5000번처럼 서비스를 꺼서 경로 자체를 없앤다. 막는 겹이 하나도 없는 공격(`"y"`)은 이 함수의 결과에 나오지 않으므로 5-7절의 `passing`으로 따로 찾는다."""),
]
