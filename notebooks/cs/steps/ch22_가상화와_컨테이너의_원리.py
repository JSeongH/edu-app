CELLS = [
    ("md", """# 22장 실습 · 하이퍼바이저, 네임스페이스, cgroup 모형

원고 22장의 세 장치를 Python 모형으로 만든다. 이 노트북은 `/proc`나 `unshare`를 쓰지 않으므로 Windows에서도 돈다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다."""),
    ("run", """PRIVILEGED = {"out", "hlt"}
print(sorted(PRIVILEGED))"""),
    ("md", """## 1. 게스트 하나 실행하기

`run_guest(program)`은 명령 목록을 앞에서부터 실행해 `(직접 실행한 명령 수, 트랩 수, 콘솔 문자열)`을 돌려준다. 특권 명령(`out`, `hlt`)은 트랩으로 세고, `out`은 글자를 그 게스트의 가상 콘솔에 붙인다. `hlt`를 만나면 멈춘다.

<details><summary>힌트</summary>

명령은 `("out", "H")`처럼 튜플이다. `op, *arg = 명령`으로 나눈다.

</details>"""),
    ("todo", """def run_guest(program):
    ...""", """def run_guest(program):
    direct = traps = 0
    console = ""
    for op, *arg in program:
        if op in PRIVILEGED:
            traps += 1
            if op == "out":
                console += arg[0]
            if op == "hlt":
                break
        else:
            direct += 1
    return direct, traps, console"""),
    ("run", """assert run_guest([("add",), ("out", "H"), ("add",), ("out", "I"), ("hlt",)]) == (2, 3, "HI")
assert run_guest([("hlt",), ("out", "X")]) == (0, 1, "")
print('통과')"""),
    ("sol", """일반 명령은 트랩 없이 실행하고 특권 명령만 하이퍼바이저가 처리한다. `hlt` 뒤의 명령은 실행되지 않는다."""),
    ("md", """## 2. 게스트 여럿을 번갈아 실행하기

`run_all(programs)`는 이름 → 명령 목록 딕셔너리를 받아, 살아 있는 게스트마다 명령을 하나씩 번갈아 실행한다. 게스트마다 가상 콘솔을 따로 두고 `{이름: 콘솔 문자열}`을 돌려준다.

<details><summary>힌트</summary>

게스트마다 다음에 실행할 위치(pc)를 따로 기억한다. `hlt`를 실행한 게스트는 목록에서 뺀다.

</details>"""),
    ("todo", """def run_all(programs):
    ...""", """def run_all(programs):
    pc = {name: 0 for name in programs}
    console = {name: "" for name in programs}
    running = list(programs)
    while running:
        for name in list(running):
            op, *arg = programs[name][pc[name]]
            pc[name] += 1
            if op == "out":
                console[name] += arg[0]
            if op == "hlt":
                running.remove(name)
    return console"""),
    ("run", """progs = {"vm1": [("add",), ("out", "H"), ("add",), ("out", "I"), ("hlt",)],
         "vm2": [("add",), ("out", "O"), ("add",), ("out", "K"), ("hlt",)],
         "vm3": [("out", "!"), ("hlt",)]}
assert run_all(progs) == {"vm1": "HI", "vm2": "OK", "vm3": "!"}
print('통과')"""),
    ("sol", """번갈아 실행해도 콘솔이 게스트마다 따로라서 출력이 섞이지 않는다. 실제 장치 하나에 바로 썼다면 `H`, `O`, `!`가 뒤섞였을 것이다."""),
    ("md", """## 3. unshare 옵션과 네임스페이스

`unshare` 옵션 목록을 받아 새로 만들어지는 네임스페이스 이름의 집합을 돌려주는 `new_namespaces(options)`를 만든다. 이름은 `/proc/self/ns`의 항목 이름(`pid`, `uts`, `net`, `mnt`, `ipc`, `user`, `cgroup`, `time`)을 쓴다. `--fork`와 `--mount-proc`는 네임스페이스를 만들지 않는다. 단, `--mount-proc`는 새 마운트 네임스페이스를 함께 만든다고 본다.

<details><summary>힌트</summary>

옵션 → 이름 딕셔너리를 만든다. 마운트는 옵션이 `--mount`인데 이름은 `mnt`다.

</details>"""),
    ("todo", """def new_namespaces(options):
    ...""", """def new_namespaces(options):
    table = {"--pid": "pid", "--uts": "uts", "--net": "net", "--mount": "mnt", "--ipc": "ipc",
             "--user": "user", "--cgroup": "cgroup", "--time": "time", "--mount-proc": "mnt"}
    return {table[o] for o in options if o in table}"""),
    ("run", """assert new_namespaces(["--fork", "--pid", "--mount-proc"]) == {"pid", "mnt"}
assert new_namespaces(["--uts"]) == {"uts"} and new_namespaces(["--fork"]) == set()
assert new_namespaces(["--net", "--ipc", "--mount"]) == {"net", "ipc", "mnt"}
print('통과')"""),
    ("sol", """`unshare(1)`에 따르면 `--mount-proc`는 새 마운트 네임스페이스를 함께 만들고 그 안에 `/proc`를 마운트한다. 그래서 호스트의 `/proc`는 바뀌지 않는다."""),
    ("md", """## 4. 층마다 하나씩 받는 PID

PID 네임스페이스는 층을 이룬다. 프로세스는 자기가 속한 층과 그 위의 모든 층에서 번호를 하나씩 받는다. `PidSpace`의 `spawn(path)`는 `path`(예: `["host", "c1"]`, 위층부터)에 속한 새 프로세스에 층마다 다음 번호를 주고 `{층 이름: 번호}`를 돌려준다. 각 층의 번호는 1부터 센다.

<details><summary>힌트</summary>

층 이름마다 지금까지 준 마지막 번호를 딕셔너리에 기억한다.

</details>"""),
    ("todo", """class PidSpace:
    def __init__(self):
        self.last = {}

    def spawn(self, path):
        ...""", """class PidSpace:
    def __init__(self):
        self.last = {}

    def spawn(self, path):
        ids = {}
        for ns in path:
            self.last[ns] = self.last.get(ns, 0) + 1
            ids[ns] = self.last[ns]
        return ids"""),
    ("run", """s = PidSpace()
for _ in range(100):
    s.spawn(["host"])
assert s.spawn(["host", "c1"]) == {"host": 101, "c1": 1}
assert s.spawn(["host", "c1"]) == {"host": 102, "c1": 2}
assert s.spawn(["host", "c2"]) == {"host": 103, "c2": 1}
print('통과')"""),
    ("sol", """컨테이너 안에서 PID 1인 프로세스가 호스트에서는 101처럼 다른 번호로 보인다. 아래층(c1)에서는 위층(host)의 번호가 보이지 않는다."""),
    ("md", """## 5. cpu.max로 받는 CPU 시간

쉬지 않고 계산하는 프로세스 하나가 `wall` 마이크로초 동안 받는 CPU 시간을 돌려주는 `cpu_time(quota, period, wall)`을 만든다. `quota`가 `"max"`면 제한이 없다. 마지막 주기가 `wall`에서 잘리면 남은 길이까지만 본다.

<details><summary>힌트</summary>

주기마다 쓸 수 있는 양은 `min(그 주기의 길이, quota)`다.

</details>"""),
    ("todo", """def cpu_time(quota, period, wall):
    ...""", """def cpu_time(quota, period, wall):
    used = 0
    for start in range(0, wall, period):
        length = min(period, wall - start)
        used += length if quota == "max" else min(length, quota)
    return used"""),
    ("run", """assert cpu_time("max", 100_000, 1_000_000) == 1_000_000
assert cpu_time(50_000, 100_000, 1_000_000) == 500_000
assert cpu_time(50_000, 100_000, 1_030_000) == 530_000
assert cpu_time(150_000, 100_000, 1_000_000) == 1_000_000
print('통과')"""),
    ("sol", """주기보다 큰 쿼터(150000)는 CPU 하나만 쓰는 프로세스에게는 제한이 아니다. Docker의 `--cpus=1.5`처럼 여러 CPU를 쓰는 묶음을 위한 값이다."""),
    ("md", """## 6. pids.max

이미 `alive`개가 있는 cgroup에서 `attempts`번 자식을 만들려 할 때 `(성공 수, 실패 수)`를 돌려주는 `spawn(attempts, limit, alive)`를 만든다. `limit`이 `"max"`면 제한이 없다.

<details><summary>힌트</summary>

지금 개수가 상한에 닿았으면 실패로 센다.

</details>"""),
    ("todo", """def spawn(attempts, limit, alive):
    ...""", """def spawn(attempts, limit, alive):
    ok = fail = 0
    for _ in range(attempts):
        if limit != "max" and alive >= limit:
            fail += 1
        else:
            alive += 1
            ok += 1
    return ok, fail"""),
    ("run", """assert spawn(30, 20, 1) == (19, 11)
assert spawn(10, 5, 2) == (3, 7)
assert spawn(5, "max", 1) == (5, 0) and spawn(3, 4, 4) == (0, 3)
print('통과')"""),
    ("sol", """상한에 닿은 뒤의 `fork`는 커널에서 `EAGAIN`으로 실패한다. 그 cgroup 밖의 프로세스는 계속 새 PID를 받을 수 있다."""),
]
