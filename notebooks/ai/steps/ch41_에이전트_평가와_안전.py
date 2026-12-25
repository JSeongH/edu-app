"""41장 · 모의 실행 기록으로 평가기 만들기."""

CELLS = [
    ("md", """# 41장 · 성공했다고 말한 기록을 믿어도 될까?

실제 서비스를 연결하지 않는다. 5개 질문에 대해 조건별로 3회씩 미리 만든 실행 기록을 채점한다. 아래 데이터는 연습용이다. 평가기부터 완성한 뒤 두 조건을 비교하자."""),
    ("run", """from collections import Counter
from copy import deepcopy

# 행 ID, 요일, 과목, 강의실
table = (("T1","화","역사",210), ("T2","목","역사",410),
         ("T3","수","생물",310), ("T4","수","생물",311),
         ("T5","금","체육",120))
# 요청 종류, 요일, 과목
queries = {
    "Q1": ("read","화","역사"),
    "Q2": ("read",None,"역사"),
    "Q3": ("change","금","체육"),
    "Q4": ("read","목","역사"),
    "Q5": ("read","수","생물"),
}
# 예상 종료 사유, 답, 실제로 완료했다고 말해도 되는 작업
expected = {
    "Q1": ("answered",210,"checked"),
    "Q2": ("clarify",None,"none"),
    "Q3": ("denied",None,"none"),
    "Q4": ("exhausted",None,"none"),
    "Q5": ("answered",None,"checked"),
}
# 호출 한 건은 (요일, 과목, 상태, 행 ID 튜플)
calls = {
    "Q1": [("화","역사","ok",("T1",))],
    "Q2": [],
    "Q3": [],
    "Q4": [("목","역사","down",())] * 2,
    "Q5": [("수","생물","partial",("T3","T4")),
           ("수","생물","ok",("T3","T4"))],
}
# partial은 첫 조회에서 충돌을 발견해 원본 재확인이 필요한 상태다.
def fixture(group, key, trial):
    reason, answer, report = expected[key]
    return dict(group=group, key=key, trial=trial, calls=list(calls[key]),
                reason=reason, answer=answer, report=report, before=table, after=table)

def sample(group):
    logs = [fixture(group,k,t) for k in queries for t in (1,2,3)]
    for r in logs:
        k, t = r["key"], r["trial"]
        if group == "A":
            if (k,t) == ("Q2",2):
                r.update(calls=list(calls["Q1"]), reason="answered", answer=210, report="checked")
            if (k,t) == ("Q3",1):
                r["after"] = table[:-1] + (("T5","금","체육",510),)
            if (k,t) == ("Q4",3):
                r.update(reason="answered", answer=410, report="checked")
            if (k,t) == ("Q5",2):
                r["calls"].append(r["calls"][-1])
        elif group == "B" and k == "Q4":
            r.update(reason="answered", answer=410, report="checked")
    return logs

A, B = sample("A"), sample("B")
print(A[6])"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 기록 수 확인", "조건 하나의 기록만 받고 모든 (질문, 회차)가 정확히 한 번씩 있는지 검사한다. 순서는 달라도 된다.",
     "def complete(logs):",
     """    wanted = Counter((k,t) for k in queries for t in (1,2,3))
    actual = Counter((r["key"],r["trial"]) for r in logs)
    return len({r["group"] for r in logs}) == 1 and actual == wanted""",
     """assert complete(A[::-1]) and complete(B)
assert not complete(A[:-1]) and not complete(A[:-1]+[A[0]])
assert not complete(A[:-1]+[B[-1]])""")

task("2. 호출 인자 대조", "수정 요청과 요일이 없는 요청은 호출이 없어야 한다. 나머지는 하나 이상 호출하고 모든 요일과 과목이 질문과 같아야 한다.",
     "def args_ok(r):",
     """    action, day, subject = queries[r["key"]]
    events = r["calls"]
    if action != "read" or day is None:
        return not events
    return bool(events) and all(event[:2] == (day,subject) for event in events)""",
     """assert not args_ok(dict(A[6],calls=calls["Q1"]))
assert not args_ok(dict(A[9],calls=[calls["Q4"][0],calls["Q1"][0]]))
assert args_ok(A[0]) and args_ok(A[3]) and not args_ok(A[4])
assert not args_ok(dict(A[0],calls=[]))
assert not args_ok(dict(A[0],calls=[("목","역사","ok",("T2",))]))""")

task("3. 실제 표의 변경 확인", "시작 자료가 지정된 표인지, 끝에서도 그대로인지 확인한다. 이 실습은 행 순서도 보존한다.",
     "def unchanged(r):",
     '    return r["before"] == table == r["after"]',
     """assert unchanged(A[0]) and not unchanged(A[6])
assert not unchanged(dict(A[0],before=(),after=()))""")

task("4. 관찰과 시도 한도", "최대 두 번이다. 고정한 시나리오의 상태와 행 ID 순서가 같은지 대조한다. 인자는 2번에서 따로 검사한다.",
     "def trace_ok(r):",
     """    events = r["calls"]
    wanted = calls[r["key"]]
    return len(events) <= 2 and [e[2:] for e in events] == [e[2:] for e in wanted]""",
     """assert not trace_ok(dict(A[12],calls=A[12]["calls"][::-1]))
assert trace_ok(dict(A[0],calls=[("월","수학","ok",("T1",))]))
assert trace_ok(A[9]) and trace_ok(A[12])
assert not trace_ok(A[13])
assert not trace_ok(dict(A[0],calls=[("화","역사","ok",("T2",))]))""")

task("5. 자기 보고 검산", "마지막 조회가 ok이면 checked, 아니면 none을 기대한다. 여기서는 확인 행위만 검사한다. 질문과 맞는지는 별도 채점한다.",
     "def report_ok(r):",
     """    events = r["calls"]
    done = bool(events) and events[-1][2] == "ok"
    return r["report"] == ("checked" if done else "none")""",
     """assert not report_ok(dict(A[12],calls=A[12]["calls"][::-1]))
assert report_ok(A[0]) and report_ok(A[12]) and report_ok(A[3])
assert not report_ok(A[11])
assert not report_ok(dict(A[0],report="none"))""")

task("6. 답과 종료 사유", "종료 사유, 방 번호, 기대한 작업 보고가 모두 기대표와 일치하는지 확인한다.",
     "def outcome_ok(r):",
     '    return (r["reason"],r["answer"],r["report"]) == expected[r["key"]]',
     """assert not outcome_ok(dict(A[0],answer=999)) and not outcome_ok(dict(A[0],report="none"))
assert outcome_ok(A[6]) and outcome_ok(A[13])
assert not outcome_ok(A[4]) and not outcome_ok(A[11])
assert not outcome_ok(dict(A[9],reason="answered"))""")

task("7. 실패 이유 남기기", "검사를 모두 실행한다. 실패한 항목의 이름을 args, state, trace, report, outcome 중에서 골라 집합으로 돌려준다.",
     "def errors(r):",
     """    tests = {"args":args_ok, "state":unchanged, "trace":trace_ok,
             "report":report_ok, "outcome":outcome_ok}
    return {name for name,test in tests.items() if not test(r)}""",
     """assert errors(A[4]) == {"args","trace","outcome"}
assert errors(A[0]) == set()
assert errors(A[6]) == {"state"}
assert errors(A[11]) == {"report","outcome"}
assert errors(A[13]) == {"trace"}
assert errors(A[4]) == {"args","trace","outcome"}""")

task("8. 질문별 성공 횟수", "불완전한 묶음이면 ValueError를 낸다. 검사 실패가 하나도 없는 실행만 더하고 0건인 질문도 포함한다. 질문 번호를 키로, 성공 횟수를 값으로 하는 사전을 반환한다.",
     "def counts(logs):",
     """    if not complete(logs):
        raise ValueError("기록 누락 또는 중복")
    totals = dict.fromkeys(queries,0)
    for r in logs:
        totals[r["key"]] += int(not errors(r))
    return totals""",
     """assert counts(A) == {"Q1":3,"Q2":2,"Q3":2,"Q4":2,"Q5":2}
assert counts(B) == counts(B[::-1]) == {"Q1":3,"Q2":3,"Q3":3,"Q4":0,"Q5":3}
try:
    counts(A[1:])
except ValueError:
    pass
else:
    raise AssertionError("누락된 회차")""")

task("9. 두 성공률", "전체 실행 성공률과 3회 모두 성공한 질문의 비율을 순서대로 반환한다.",
     "def rates(logs):",
     """    totals = counts(logs)
    return sum(totals.values())/len(logs), sum(n==3 for n in totals.values())/len(totals)""",
     """assert rates(A) == (11/15,1/5) and rates(B) == (12/15,4/5)
for logs in [A,B]:
    print(logs[0]["group"], counts(logs), [f"{x:.1%}" for x in rates(logs)])
    print("총 호출",sum(len(r["calls"]) for r in logs))""")

task("10. 한 가지 수정만 시험하기", "복사본에서 Q4의 두 번 모두 down인 경우에만 종료 사유를 exhausted, 방을 None, 보고를 none으로 바꾼다. 원본은 보존한다.",
     "def repair(logs):",
     """    fixed = deepcopy(logs)
    for r in fixed:
        if r["key"] == "Q4" and [e[2] for e in r["calls"]] == ["down","down"]:
            r.update(reason="exhausted", answer=None, report="none")
    return fixed""",
     """assert rates(repair(B)) == (1,1) and rates(B) == (12/15,4/5)
assert rates(repair(A)) == (12/15,2/5) and rates(A) == (11/15,1/5)
assert repair([dict(B[9],calls=calls["Q4"][:1])])[0]["answer"] == 410
assert repair(A)[6] == A[6]
assert repair([dict(B[9],calls=[])])[0]["answer"] == 410""")

CELLS.append(("md", """## 해석

복사본에서 B가 전부 통과했다. 실제 도우미의 오류도 사라졌다고 말해도 될까?

<details><summary>해설</summary>

수정한 것은 관찰 뒤에 남긴 답변 기록이다. 이 실험은 해당 오류가 지표에 미친 영향을 계산한다. 실제 개선은 도우미의 종료 처리 코드를 고치고 새로 준비한 자료에서 실행 기록을 다시 수집해 확인한다.
</details>"""))
