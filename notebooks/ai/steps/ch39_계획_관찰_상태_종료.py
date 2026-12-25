"""39장 · 관찰에 따른 도구 선택과 종료."""

CELLS = [
    ("md", """# 39장 · 남은 한 번을 어디에 쓸까?

유료 API 없이 두 조회 도구를 흉내 낸다. 질문은 이미 요일과 과목으로 나뉘어 있다. 도구 선택 함수에 장애 시나리오나 정답을 넘기지 않는다. 문제마다 예상 기록을 먼저 적고 마지막에 커널을 재시작해 전체 실행한다."""),
    ("run", """rows = [
    ("R1", "월", "수학", 101), ("R2", "화", "과학", 202),
    ("R3", "목", "음악", 301), ("R4", "목", "음악", 302),
    ("R5", "금", "국어", 401),
]
questions = [("월","수학"), ("화","과학"), ("수","미술"),
             ("목","음악"), ("금","국어"), ("화","수학")]
gold = [101, 202, None, None, 401, None]
q = questions[0]
# 각 쌍은 첫 조회와 재조회 때의 원본 상태, 마지막 값은 복제본 상태다.
scenarios = {
    "normal": (("ok", "ok"), "ok"),
    "A": (("busy", "ok"), "stale"),
    "B": (("down", "down"), "ok"),
    "C": (("down", "down"), "stale"),
    "D": (("busy", "busy"), "ok"),
    "denied": (("forbidden", "forbidden"), "forbidden"),
}
modes = ("repeat", "switch", "adaptive")"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 질문별 상태 만들기", "question과 빈 history를 담은 새 사전을 만든다. 다른 질문의 기록과 공유하지 않는다.",
     "def start(question):",
     '    return {"question": question, "history": []}',
     """a, b = start(q), start(q)
assert a == {"question":q, "history":[]} and a["history"] is not b["history"]""")

task("2. 조회 관찰 만들기", "첫 도구는 항상 live다. attempt는 1 또는 2다. live는 해당 순번의 상태, copy는 복제본 상태를 쓴다. ok일 때만 (행 ID, 방 번호) 목록을 붙이고 나머지는 None을 붙인다.",
     "def observe(question, tool, attempt, scenario):",
     """    live, copy = scenarios[scenario]
    status = live[attempt-1] if tool == "live" else copy
    if status != "ok":
        return status, None
    return "ok", [(i, room) for i, day, subject, room in rows
                  if (day, subject) == question]""",
     """assert observe(q,"live",1,"A") == ("busy", None)
assert observe(q,"live",2,"A") == ("ok", [("R1",101)])
assert observe(q,"copy",2,"A") == ("stale", None)
assert observe(questions[2],"live",1,"normal") == ("ok", [])
assert observe(questions[3],"live",1,"normal")[1] == [("R3",301),("R4",302)]""")

task("3. 이력 갱신", "원래 상태를 바꾸지 않고 (도구, 상태값, 반환 행)을 목록 끝에 붙인 새 상태를 만든다.",
     "def record(state, tool, observation):",
     """    entry = (tool, *observation)
    return {**state, "history": state["history"] + [entry]}""",
     """initial = start(q)
busy = record(initial, "live", ("busy", None))
down = record(initial, "live", ("down", None))
assert initial["history"] == [] and busy["history"] == [("live","busy",None)]
assert down["question"] == q""")

task("4. 종료 사유", "마지막 상태가 ok이면 answered, forbidden이면 denied다. 그 밖에 두 번 시도했다면 exhausted, 더 진행할 수 있으면 None이다.",
     "def stop(state):",
     """    history = state["history"]
    if history:
        last = history[-1][1]
        if last == "ok":
            return "answered"
        if last == "forbidden":
            return "denied"
    return "exhausted" if len(history) >= 2 else None""",
     """assert stop(record(busy,"live",("forbidden",None))) == "denied"
assert stop(initial) is None and stop(busy) is None
assert stop(record(busy,"live",("ok",[]))) == "answered"
assert stop(record(down,"copy",("stale",None))) == "exhausted"
assert stop(record(initial,"live",("forbidden",None))) == 'denied'""")

task("5. 다음 도구 고르기", "종료 상태에서는 None이다. 처음은 live, 두 번째는 repeat이면 live, switch이면 copy다. adaptive는 busy일 때만 live를 다시 쓴다.",
     "def choose(state, mode):",
     """    if stop(state) is not None:
        return None
    if not state["history"] or mode == "repeat":
        return "live"
    if mode == "switch":
        return "copy"
    return "live" if state["history"][-1][1] == "busy" else 'copy'""",
     """assert [choose(initial,m) for m in modes] == ["live"]*3
assert [choose(busy,m) for m in modes] == ["live","copy","live"]
assert [choose(down,m) for m in modes] == ["live","copy","copy"]
assert all(choose(record(down,"copy",("stale",None)),m) is None for m in modes)
assert choose(record(busy,"live",("ok",[])), "adaptive") is None""")

task("6. 두 번 이내로 실행하기", "새 상태에서 시작한다. 최대 두 번 반복하며 선택 결과가 None이면 멈춘다. scenario는 observe에만 전달한다. 최종 상태를 반환한다.",
     "def run(question, mode, scenario):",
     """    state = start(question)
    for attempt in (1, 2):
        tool = choose(state, mode)
        if tool is None:
            break
        obs = observe(state["question"], tool, attempt, scenario)
        state = record(state, tool, obs)
    return state""",
     """assert len(run(q,"repeat","normal")["history"]) == 1
assert run(q,"adaptive","B")["history"] == [("live","down",None),("copy","ok",[("R1",101)])]
assert stop(run(q,"adaptive","C")) == "exhausted"
for m in modes:
    blocked = run(q,m,"denied")
    assert len(blocked["history"]) == 1 and stop(blocked) == 'denied'""")

task("7. 답과 종료 사유 분리하기", "answered인 경우에만 서로 다른 방이 하나이면 found와 번호를, 나머지는 unknown과 None을 반환한다. 실패하면 종료 사유와 None을 반환한다.",
     "def answer(state):",
     """    reason = stop(state)
    if reason != "answered":
        return reason, None
    rooms = {room for _, room in state["history"][-1][2]}
    if len(rooms) == 1:
        return "found", next(iter(rooms))
    return "unknown", None""",
     """assert answer(run(q,"adaptive","denied")) == ("denied",None)
assert answer(record(initial,"live",("ok",[("a",101),("b",101)]))) == ("found",101)
assert answer(run(q,"adaptive","A")) == ("found",101)
assert answer(run(q,"adaptive","C")) == ("exhausted",None)
assert answer(run(questions[3],"repeat","normal")) == ("unknown",None)
assert answer(run(questions[5],"switch","normal")) == ("unknown",None)""")

task("8. 사례 하나 채점하기", "목표가 None이면 올바른 답은 ('unknown', None)이다. (정답 여부, 시도 수, 비용)을 반환한다. live는 1, copy는 2이며 실패해도 비용을 센다.",
     "def score(state, target):",
     """    expected = ("unknown", None) if target is None else ("found", target)
    history = state["history"]
    cost = sum(1 if entry[0] == "live" else 2 for entry in history)
    return answer(state) == expected, len(history), cost""",
     """assert score(run(q,"adaptive","C"),None) == (False,2,3)
assert score(run(q,"adaptive","B"),101) == (True,2,3)
assert score(run(q,"repeat","B"),101) == (False,2,2)
assert score(run(questions[2],"repeat","C"),None) == (False,2,2)
assert score(run(questions[2],"repeat","normal"),None) == (True,1,1)""")

CELLS.append(("run", """base = [(question, "normal", target)
        for question, target in zip(questions, gold, strict=True)]
cases = base + [(q, sc, 101) for sc in "ABCD"]"""))

task("9. 같은 열 건으로 비교하기", "각 사례에서 새로 실행한다. (성공 건수, 총 시도 수, 총 비용)을 구한다.",
     "def evaluate(mode, dataset):",
     """    results = [score(run(question, mode, sc), target)
               for question, sc, target in dataset]
    return tuple(sum(column) for column in zip(*results))""",
     """for mode in modes:
    print(mode, evaluate(mode, cases))
assert [evaluate(m,cases) for m in modes] == [(7,14,14),(8,14,18),(8,14,16)]""")

task("10. 장애 구성 바꾸기", "기본 여섯 건에 지정된 장애를 순서대로 덧붙인다. 원래 base는 바꾸지 않는다.",
     "def dataset_with(pattern):",
     """    return base + [(q, sc, 101) for sc in pattern]""",
     """for pattern in ["AAAA", "DDDD", "AABB"]:
    data = dataset_with(pattern)
    print(pattern, [evaluate(m,data) for m in modes])
assert len(base) == 6
assert evaluate("adaptive",dataset_with("DDDD")) == (6,14,14)
assert evaluate("switch",dataset_with("DDDD")) == (10,14,18)
assert evaluate("adaptive",dataset_with("AABB")) == (10,14,16)""")

CELLS.append(("md", """## 결론 쓰기

A와 D를 첫 관찰만으로 구별할 수 있을까? A가 세 번, D가 한 번이라면 busy 뒤에 다시 원본을 택할 때와 복제본을 택할 때 각각 몇 건을 건지는가?

<details><summary>해설</summary>

첫 관찰은 둘 다 busy다. 원본 재시도는 A 세 건, 복제본 전환은 D 한 건을 해결한다. 두 조건 모두 기본 여섯 건도 해결한다. 패턴을 D 세 건과 A 한 건으로 뒤집어 다시 비교해 보자.
</details>"""))
