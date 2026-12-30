CELLS = [
    ("md", """# 0장 실습 · 실험망 주소표 읽기

0-8절에서 확인한 규칙을 코드로 옮긴다. 실험망은 `10.77.0.0/28`이고 게이트웨이는 `10.77.0.1`이다. Docker 없이 Python 3.12 표준 라이브러리만 쓴다. 빈칸 `...`를 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """GATEWAY = "10.77.0.1"

# 주소표: 이름 -> (주소, 듣는 주소). 듣는 주소는 그 기계의 서버가 어느 주소에서 연결을 받는지다.
TABLE = {
    "alpha": ("10.77.0.2", "0.0.0.0"),
    "beta": ("10.77.0.3", "0.0.0.0"),
    "host-dev": (GATEWAY, "127.0.0.1"),   # 내 PC에서 127.0.0.1로만 띄운 서버
    "host-lab": (GATEWAY, GATEWAY),       # 내 PC에서 게이트웨이 주소로 띄운 서버
    "dns-google": ("8.8.8.8", "0.0.0.0"), # 바깥 주소
}
print(len(TABLE), "개 항목")"""),
    ("md", """## 1. 실험망 안의 주소인가

`10.77.0.0/28`은 `10.77.0.0`부터 `10.77.0.15`까지 16개 주소다(계산법은 2장). 문자열 주소가 이 범위 안이면 `True`를 돌려준다. 앞 세 자리가 `10.77.0`이고 끝자리가 0~15인지 본다.

<details><summary>힌트</summary>

`ip.split(".")`로 네 조각을 얻는다. 앞 세 조각을 `["10", "77", "0"]`과 비교하고, 끝 조각을 `int`로 바꿔 범위를 본다.

</details>"""),
    ("todo", """def in_lab(ip):
    return ...""", """def in_lab(ip):
    a, b, c, d = ip.split(".")
    return [a, b, c] == ["10", "77", "0"] and 0 <= int(d) <= 15"""),
    ("run", """assert in_lab("10.77.0.2") and in_lab("10.77.0.0") and in_lab("10.77.0.15")
assert not in_lab("10.77.0.16") and not in_lab("10.77.1.2") and not in_lab("8.8.8.8")
print("통과")"""),
    ("sol", """앞 세 조각이 같고 끝자리가 0~15이면 실험망 안이다. `10.77.0.16`은 끝자리가 범위를 넘고, `10.77.1.2`는 1장의 다른 실험망이다."""),
    ("md", """## 2. 실험망의 컨테이너에서 닿는가

실험망의 컨테이너가 `TABLE`의 대상 하나에 닿는지 판정한다. 0-8절의 표를 그대로 옮긴다.

- 대상 주소가 게이트웨이이면: 그 서버의 듣는 주소가 게이트웨이이거나 `0.0.0.0`일 때만 닿는다.
- 대상 주소가 실험망 안이면 닿는다.
- 그 밖(바깥)은 닿지 않는다.

<details><summary>힌트</summary>

게이트웨이도 `in_lab`으로는 참이므로, 게이트웨이 검사를 먼저 한다.

</details>"""),
    ("todo", """def reachable(name):
    ip, listen = TABLE[name]
    return ...""", """def reachable(name):
    ip, listen = TABLE[name]
    if ip == GATEWAY:
        return listen in (GATEWAY, "0.0.0.0")
    return in_lab(ip)"""),
    ("run", """assert reachable("beta") and reachable("host-lab")
assert not reachable("host-dev") and not reachable("dns-google")
print("통과")"""),
    ("sol", """`host-dev`는 게이트웨이 주소로 불러도 `127.0.0.1`에서만 들어 연결을 받지 않는다. 게이트웨이를 `in_lab`보다 먼저 봐야 이 경우를 가를 수 있다."""),
    ("md", """## 3. 서로 닿는 컨테이너 쌍

실험망 안의 컨테이너 이름 목록을 받아, 서로 닿는 쌍 `(a, b)`를 `a < b`인 것만 이름 순으로 모두 돌려준다. 같은 실험망의 컨테이너끼리는 모두 닿는다. 자기 자신과의 쌍은 넣지 않는다.

<details><summary>힌트</summary>

`itertools.combinations(sorted(names), 2)`는 순서를 바꾼 중복과 자기 자신을 빼고 두 개씩 고른다.

</details>"""),
    ("todo", """from itertools import combinations

def pairs(names):
    return ...""", """from itertools import combinations

def pairs(names):
    return list(combinations(sorted(names), 2))"""),
    ("run", """assert pairs(["beta", "alpha"]) == [("alpha", "beta")]
assert pairs(["c", "a", "b"]) == [("a", "b"), ("a", "c"), ("b", "c")]
assert pairs(["solo"]) == []
print("통과")"""),
    ("sol", """두 개씩 고르는 조합은 순서를 따지지 않으므로 `(b, a)`가 따로 나오지 않는다. 입력을 먼저 정렬하면 각 쌍도 이름 순이 된다."""),
    ("md", """## 4. 스캔해도 되는 대상 거르기

10장에서 스캔을 하기 전에 대상 목록을 거르는 함수를 미리 만든다. 0-3절과 0-8절의 규칙에 따라 **실험망 안이고 게이트웨이가 아닌 주소**만 남긴다. 입력 순서를 지킨다.

<details><summary>힌트</summary>

리스트 컴프리헨션에 조건 두 개를 `and`로 잇는다.

</details>"""),
    ("todo", """def scan_targets(ips):
    return ...""", """def scan_targets(ips):
    return [ip for ip in ips if in_lab(ip) and ip != GATEWAY]"""),
    ("run", """assert scan_targets(["10.77.0.3", "10.77.0.1", "192.168.0.1", "10.77.0.2"]) == ["10.77.0.3", "10.77.0.2"]
assert scan_targets(["8.8.8.8", GATEWAY]) == []
print("통과")"""),
    ("sol", """공유기 주소(`192.168.0.1` 같은)와 게이트웨이(내 PC 자신)는 빠진다. 서브넷 전체가 아니라 컨테이너 주소를 하나씩 남긴다."""),
    ("md", """## 5. `docker compose ps` 출력 읽기

0-7절의 `docker compose -p ns00 ps --format '{{.Service}} {{.State}}'` 출력 문자열을 받아 `{서비스: 상태}` 사전을 돌려준다. 빈 줄은 건너뛴다.

<details><summary>힌트</summary>

`text.splitlines()`로 줄을 나누고, 각 줄을 `split()`으로 두 조각을 얻는다.

</details>"""),
    ("todo", """def parse_ps(text):
    return ...""", """def parse_ps(text):
    out = {}
    for line in text.splitlines():
        if line.strip():
            service, state = line.split()
            out[service] = state
    return out"""),
    ("run", """assert parse_ps("alpha running\\nbeta running\\n") == {"alpha": "running", "beta": "running"}
assert parse_ps("alpha exited\\n\\n") == {"alpha": "exited"}
print("통과")"""),
    ("sol", """줄마다 서비스 이름과 상태가 공백 하나로 나뉜다. 마지막 줄바꿈 뒤의 빈 줄은 `strip()`으로 걸러 낸다."""),
]
