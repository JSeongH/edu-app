CELLS = [
    ("md", """# 10장 실습 · 프로세스 상태와 프로세스 간 통신

10장 원고의 상태 모형, 종료 코드, 파이프 규칙을 코드로 옮긴다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 점검 셀이 `통과`를 찍으면 다음 문제로 간다. 이 노트북은 `os.fork`를 쓰지 않으므로 Windows와 Linux에서 모두 돈다. 바깥 네트워크와 파일은 쓰지 않는다."""),
    ("run", """import subprocess, sys

TRANSITIONS = {
    ("생성", "허락"): "준비",
    ("준비", "배정"): "실행",
    ("실행", "타이머"): "준비",
    ("실행", "입출력 요청"): "대기",
    ("대기", "입출력 완료"): "준비",
    ("실행", "종료"): "좀비",
    ("좀비", "부모의 wait"): "사라짐",
}
print("준비 완료")"""),
    ("md", """## 1. 전이 한 번

`step(state, event)`는 `TRANSITIONS`에 있는 전이면 새 상태를 돌려주고, 없으면 `ValueError`를 낸다.

<details><summary>힌트</summary>

`(state, event)` 튜플이 사전의 키다. `in`으로 먼저 확인한다.

</details>"""),
    ("todo", """def step(state, event):
    ...""", """def step(state, event):
    if (state, event) not in TRANSITIONS:
        raise ValueError(f"{state} 상태에서는 '{event}' 사건이 일어날 수 없다")
    return TRANSITIONS[(state, event)]"""),
    ("run", """assert step("준비", "배정") == "실행"
assert step("대기", "입출력 완료") == "준비"
try:
    step("대기", "배정")
except ValueError:
    pass
else:
    raise AssertionError("대기 → 실행은 거부해야 한다")
print("통과")"""),
    ("sol", """표에 없는 전이를 조용히 넘기면 대기 중인 프로세스가 CPU를 받는 잘못된 모형이 된다. 그래서 예외로 막는다."""),
    ("md", """## 2. 사건 목록 따라가기

`trace(events)`는 `"생성"`에서 시작해 사건을 차례로 적용하고, 거친 상태를 시작 상태까지 포함해 리스트로 돌려준다.

<details><summary>힌트</summary>

리스트를 `["생성"]`으로 시작하고, 사건마다 `step`의 결과를 덧붙인다.

</details>"""),
    ("todo", """def trace(events):
    ...""", """def trace(events):
    states = ["생성"]
    for e in events:
        states.append(step(states[-1], e))
    return states"""),
    ("run", """assert trace(["허락", "배정", "타이머"]) == ["생성", "준비", "실행", "준비"]
assert trace(["허락", "배정", "입출력 요청", "입출력 완료"])[-1] == "준비"
assert trace([]) == ["생성"]
print("통과")"""),
    ("sol", """입출력이 끝난 프로세스는 준비 상태로 돌아간다. 다시 실행되려면 `배정` 사건이 한 번 더 있어야 한다."""),
    ("md", """## 3. 좀비와 고아 찾기

`table`은 프로세스 기록 목록이다. 각 기록은 `(pid, ppid, state)`이고 state는 `"R"`(실행), `"S"`(대기), `"Z"`(좀비) 중 하나다. `inspect(table)`은 `(좀비 PID 목록, 고아 PID 목록)`을 각각 오름차순으로 돌려준다. 고아는 부모 PID가 표에 없는 프로세스이고, PID 1은 고아로 세지 않는다.

<details><summary>힌트</summary>

표에 있는 PID를 먼저 집합으로 모은다. 좀비는 state만 보고, 고아는 ppid가 그 집합에 있는지 본다.

</details>"""),
    ("todo", """def inspect(table):
    ...""", """def inspect(table):
    pids = {pid for pid, _, _ in table}
    zombies = sorted(pid for pid, _, st in table if st == "Z")
    orphans = sorted(pid for pid, ppid, _ in table if pid != 1 and ppid not in pids)
    return zombies, orphans"""),
    ("run", """t = [(1, 0, "S"), (40, 1, "S"), (41, 40, "Z"), (42, 40, "R"), (77, 55, "S")]
assert inspect(t) == ([41], [77])
assert inspect([(1, 0, "S")]) == ([], [])
print("통과")"""),
    ("sol", """좀비 41은 부모 40이 아직 wait하지 않은 자식이다. 77은 부모 55가 표에 없다. wait(2)에 따르면 Linux에서는 이런 자식을 init(1)이 넘겨받는다."""),
    ("md", """## 4. 종료 코드 읽기

`describe(code)`는 `subprocess`의 `returncode`를 글로 바꾼다. 0이면 `"성공"`, 양수 N이면 `"실패 코드 N"`, 음수 -N이면 `"신호 N(이름)으로 끝남"`이다. 이름은 아래 `SIGNALS`에서 찾고, 없으면 `"?"`로 쓴다.

<details><summary>힌트</summary>

음수일 때는 `-code`가 신호 번호다. `SIGNALS.get(n, "?")`를 쓴다.

</details>"""),
    ("run", """SIGNALS = {2: "SIGINT", 9: "SIGKILL", 13: "SIGPIPE", 15: "SIGTERM"}"""),
    ("todo", """def describe(code):
    ...""", """def describe(code):
    if code == 0:
        return "성공"
    if code > 0:
        return f"실패 코드 {code}"
    n = -code
    return f"신호 {n}({SIGNALS.get(n, '?')})으로 끝남\""""),
    ("run", """assert describe(0) == "성공"
assert describe(7) == "실패 코드 7"
assert describe(-15) == "신호 15(SIGTERM)으로 끝남"
assert describe(-6) == "신호 6(?)으로 끝남"
print("통과")"""),
    ("sol", """양수는 프로그램이 스스로 고른 값이고, 음수는 POSIX에서 신호로 끝났다는 표시다. 같은 숫자 크기라도 부호에 따라 뜻이 전혀 다르다."""),
    ("md", """## 5. 파이프에서 read가 하는 일

`read_result(buffered, writers_open)`는 파이프의 읽는 끝에서 `read`를 부를 때 일어나는 일을 돌려준다. `buffered`는 버퍼에 남은 바이트 수, `writers_open`은 열려 있는 쓰기 끝 파일 디스크립터 수다. 돌려줄 값은 `"데이터"`, `"EOF"`, `"기다림"` 중 하나다.

<details><summary>힌트</summary>

버퍼에 바이트가 있으면 쓰기 끝과 상관없이 읽힌다. 버퍼가 비었을 때만 쓰기 끝 수를 본다.

</details>"""),
    ("todo", """def read_result(buffered, writers_open):
    ...""", """def read_result(buffered, writers_open):
    if buffered > 0:
        return "데이터"
    return "기다림" if writers_open > 0 else "EOF\""""),
    ("run", """assert read_result(3, 0) == "데이터"
assert read_result(0, 0) == "EOF"
assert read_result(0, 1) == "기다림"
assert read_result(0, 2) == "기다림"
print("통과")"""),
    ("sol", """쓰기 끝이 하나라도 열려 있으면 커널은 데이터가 더 올 수 있다고 본다. 그래서 부모가 자기 사본을 닫지 않으면 읽는 쪽이 끝나지 않는다."""),
    ("md", """## 6. 자식 프로세스에게 계산 맡기기

`sum_by_child(numbers)`는 실행 중인 Python(`sys.executable`)을 자식으로 띄워 `CHILD` 코드를 실행하고, 숫자를 한 줄에 하나씩 표준 입력으로 보낸 뒤 자식이 찍은 합을 정수로 돌려준다. `subprocess.run`의 `input`과 `capture_output`, `text`를 쓴다.

<details><summary>힌트</summary>

`input="\\n".join(map(str, numbers))`처럼 글로 만든다. `run`은 입력을 다 보낸 뒤 쓰기 끝을 닫아 주므로 자식이 EOF를 본다. 결과는 `int(r.stdout)`다.

</details>"""),
    ("run", """CHILD = "import sys; print(sum(int(line) for line in sys.stdin if line.strip()))\""""),
    ("todo", """def sum_by_child(numbers):
    ...""", """def sum_by_child(numbers):
    r = subprocess.run([sys.executable, "-c", CHILD], input="\\n".join(map(str, numbers)),
                       capture_output=True, text=True)
    return int(r.stdout)"""),
    ("run", """assert sum_by_child([1, 2, 3]) == 6
assert sum_by_child(range(1, 101)) == 5050
assert sum_by_child([]) == 0
print("통과")"""),
    ("sol", """두 프로세스는 메모리를 나누지 않으므로 숫자를 글로 바꿔 파이프로 보내고, 결과도 글로 받아 다시 정수로 바꿨다. 프로세스 간 통신은 늘 이렇게 바이트를 주고받는 일이다."""),
]
