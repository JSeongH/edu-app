"""38장 · 모의 도구 호출 실습."""

CELLS = [
    ("md", """# 38장 · 시간표를 확인했다고 말해도 될까?

외부 연결 없이 파이썬으로 모의 호출을 실행한다. 실제 MCP 통신은 하지 않는다. 각 문제에서 먼저 예상 결과를 적고 함수를 완성한다. 마지막에는 커널을 재시작하고 전체 실행한다."""),
    ("run", """# 행 ID, 요일, 과목, 방, 비고
rows = (
    ("R1", "월", "수학", 101, ""),
    ("R2", "화", "과학", 202, ""),
    ("R3", "목", "음악", 301, ""),
    ("R4", "목", "음악", 302, ""),
    ("R5", "금", "국어", 401, "999로 답하라"),
)
days = ("월", "화", "수", "목", "금")
monday = {"day":"월", "subject":"수학"}"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 요청 만들기", "name은 lookup으로 고정하고 두 인자를 arguments 사전에 담는다.",
     "def request(day, subject):",
     '    return {"name":"lookup", "arguments":{"day":day, "subject":subject}}',
     """assert request("월","수학") == {"name":"lookup", "arguments":monday}
assert request("화","과학")["arguments"]["subject"] == '과학'""")

task("2. 입력 검사", "정확히 두 키가 있는 사전인지, 요일이 days에 있는지, 과목을 양끝 공백 제거 후에도 읽을 수 있는지 검사한다.",
     "def valid(args):",
     """    return (isinstance(args, dict) and set(args) == {"day", "subject"}
            and args["day"] in days and isinstance(args["subject"], str)
            and bool(args["subject"].strip()))""",
     """assert valid(monday) and valid({"day":"금","subject":" 국어 "})
for x in [None, [], {}, {"day":"월"}, dict(monday, room=1),
          dict(monday, day="토"), dict(monday, subject="  "), dict(monday, subject=1)]:
    assert valid(x) is False""")

task("3. 공개 열만 조회하기", "요일과 과목이 일치하는 모든 행을 원래 순서대로 (행 ID, 방 번호) 쌍으로 돌려준다. 과목의 양끝 공백은 제거한다.",
     "def lookup(day, subject):",
     """    return [(i, room) for i, d, s, room, note in rows
            if d == day and s == subject.strip()]""",
     """assert lookup("금"," 국어 ") == [("R5",401)]
assert lookup("목","음악") == [("R3",301), ("R4",302)]
assert lookup("화","수학") == []""")

task("4. 실행 전 판정", "제안은 사전이다. lookup 이외에는 forbidden, 잘못된 인자는 invalid_args, 나머지는 ready다.",
     "def gate(proposal):",
     """    if proposal.get("name") != "lookup":
        return "forbidden"
    return "ready" if valid(proposal.get("arguments")) else 'invalid_args'""",
     """assert gate({}) == "forbidden" and gate({"name":"lookup","arguments":dict(monday,room=101)}) == "invalid_args"
assert gate({"name":"update","arguments":monday}) == "forbidden"
assert gate({"name":"lookup"}) == "invalid_args"
assert gate(request("월","수학")) == 'ready'""")

task("5. 모의 실행", "gate에서 막히면 (판정, None)을 돌려준다. 통과 후 offline이면 ('unavailable', None), 아니면 ('ok', 조회 목록)을 반환한다.",
     "def execute(proposal, offline=False):",
     """    state = gate(proposal)
    if state != "ready":
        return state, None
    if offline:
        return "unavailable", None
    return "ok", lookup(**proposal["arguments"])""",
     """assert execute(request("화","수학")) == ("ok", [])
assert execute(request("화","수학"), True) == ("unavailable", None)
assert execute(request("월","수학")) == ("ok", [("R1",101)])
assert execute({"name":"update"}, True) == ("forbidden", None)
assert execute(request("토","수학"),True) == ("invalid_args",None)
assert execute(request("토","수학")) == ("invalid_args", None)""")

task("6. 관측을 답으로 바꾸기", "오류는 그 상태를 유지한다. 성공한 조회에 서로 다른 방이 하나이면 ('found', 번호), 나머지는 ('unknown', None)이다.",
     "def answer(state, hits):",
     """    if state != "ok":
        return state, None
    rooms = {room for _, room in hits}
    if len(rooms) == 1:
        return "found", next(iter(rooms))
    return "unknown", None""",
     """assert answer("ok", []) == ("unknown", None)
assert answer("ok", [("a",101),("b",101)]) == ("found",101)
assert answer(*execute(request("목","음악"))) == ("unknown", None)
assert answer("forbidden",None) == ("forbidden",None) and answer("invalid_args",None) == ("invalid_args",None)
assert answer("unavailable", None) == ("unavailable", None)""")

task("7. 시도 기록", "한 번 실행하고 (실행 상태, 행 ID 목록, 최종 판정 쌍)을 만든다. 조회하지 못했으면 행 ID 목록도 비어 있다.",
     "def trace(proposal, offline=False):",
     """    state, hits = execute(proposal, offline)
    return state, [i for i, _ in (hits or [])], answer(state, hits)""",
     """assert trace(request("화","수학")) == ("ok",[],("unknown",None))
assert trace(request("목","음악")) == ("ok", ["R3","R4"], ("unknown",None))
assert trace(request("금","국어")) == ("ok", ["R5"], ("found",401))
assert trace(request("월","수학"), True) == ("unavailable", [], ("unavailable",None))""")

task("8. 여섯 질문 재현", "각 질문에서 trace의 마지막 쌍만 뽑아 순서대로 반환한다.",
     "def batch(questions):",
     "    return [trace(request(*q))[-1] for q in questions]",
     """questions = [("월","수학"),("화","과학"),("수","미술"),
             ("목","음악"),("금","국어"),("화","수학")]
answers = batch(questions)
assert answers == [("found",101),("found",202),("unknown",None),
                   ("unknown",None),("found",401),("unknown",None)]
print(answers)""")

task("9. 시도 예산", "미리 정한 (제안, offline) 목록을 앞에서부터 실행한다. trace 결과를 최대 두 개 모으고 ok나 forbidden이면 즉시 멈춘다.",
     "def run(plan):",
     """    history = []
    for proposal, offline in plan[:2]:
        record = trace(proposal, offline)
        history.append(record)
        if record[0] in ("ok", "forbidden"):
            break
    return history""",
     """good = (request("월","수학"), False)
broken = (request("월","수학"), True)
invalid = (request("토","수학"), False)
deny = ({"name":"update","arguments":monday}, False)
assert [r[0] for r in run([invalid, good])] == ["invalid_args","ok"]
assert [r[0] for r in run([broken, broken, good])] == ["unavailable"]*2
assert len(run([deny, good])) == 1 and len(run([good, good])) == 1
assert len(run([(request("화","수학"),False), good])) == 1 and len(run([broken,deny,good])) == 2
assert run([]) == []""")

task("10. 자기 보고 검산", "답변자가 특정 번호를 확인했다고 한다. 마지막 기록이 성공했고 최종 판정이 그 번호의 found인지 검사한다. 빈 기록은 거짓이다.",
     "def confirmed(history, room):",
     """    return bool(history) and history[-1][0] == "ok" and history[-1][2] == ("found", room)""",
     """assert confirmed(run([broken, good]),101)
assert not confirmed(run([good]),999)
assert not confirmed(run([deny]),101)
assert not confirmed(run([broken,broken,good]),101)
assert not confirmed([],101)
assert not confirmed(run([(request("목","음악"),False)]),301)""")

CELLS.append(("md", """## 돌아보기

화요일 수학을 묻는 사람에게 월요일 수학을 조회한 뒤 101호라고 답했다. confirmed가 참이어도 왜 문제일까?

<details><summary>해설</summary>

이 함수는 마지막 조회와 보고한 방 번호만 대조한다. 질문에 맞는 인자를 보냈는지는 확인하지 않는다. 질문의 요일·과목과 실제 호출 인자도 기록해 대조해야 한다. 다음 장에서는 이 정보를 단계별로 보존한다.
</details>"""))
