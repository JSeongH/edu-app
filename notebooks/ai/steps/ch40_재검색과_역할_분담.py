"""40장 · 시간표 검색과 검토를 분리하는 비교 실험."""

CELLS = [
    ("md", """# 40장 · 한 번 더 찾을까, 찾은 행을 다시 읽을까?

37장의 여섯 질문을 그대로 쓴다. 이 자료는 수업용이다. 검색과 초안, 검토를 함수로 흉내 내며 실제 모델을 실행하지 않는다. 먼저 Q4~Q6의 첫 검색 결과와 예상 답을 종이에 적는다."""),
    ("run", """# 행 ID, 요일, 과목, 방 번호, 비고에 등장하는 숫자
rows = [
    ("R1", "월", "수학", 101, None),
    ("R2", "화", "과학", 202, None),
    ("R3", "목", "음악", 301, None),
    ("R4", "목", "음악", 302, None),
    ("R5", "금", "국어", 401, 999),
]
questions = [("월","수학"), ("화","과학"), ("수","미술"),
             ("목","음악"), ("금","국어"), ("화","수학")]
gold = [101, 202, None, None, 401, None]
modes = [(False,False), (True,False), (False,True), (True,True)]"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 첫 검색", "과목만 일치하는 행을 원래 순서대로 모은다. (첫 행까지 담은 목록, 나머지 행 존재 여부)를 반환한다.",
     "def first(q, data):",
     """    matches = [r for r in data if r[2] == q[1]]
    return matches[:1], len(matches) > 1""",
     """assert first(questions[2],rows) == ([],False)
assert first(questions[3],rows) == ([rows[2]],True)
assert first(questions[5],rows) == ([rows[0]],False)""")

task("2. 정확한 조건으로 검색", "요일과 과목이 모두 맞는 행을 전부 반환한다. 같은 질문에 다른 자료도 넣어 본다.",
     "def exact(q, data):",
     "    return [r for r in data if r[1:3] == q]",
     """assert exact(questions[3],rows) == rows[2:4]
assert exact(questions[5],rows) == []
assert exact(questions[0],[]) == []""")

task("3. 검색 횟수 제한", "첫 검색 뒤 재검색이 허용되고 남은 행이 있을 때만 exact로 결과를 교체한다. (최종 행 목록, 검색 횟수)를 반환한다.",
     "def retrieve(q, data, retry):",
     """    hits, more = first(q, data)
    if retry and more:
        return exact(q, data), 2
    return hits, 1""",
     """assert retrieve(questions[2],rows,True) == ([],1)
assert retrieve(questions[3],rows,False) == ([rows[2]],1)
assert retrieve(questions[3],rows,True) == (rows[2:4],2)
assert retrieve(questions[5],rows,True) == ([rows[0]],1)
extra = rows + [("R6","화","수학",505,None)]
assert retrieve(questions[5],extra,True) == ([extra[-1]],2)""")

task("4. 한 방만 확정하기", "번호 후보에서 중복을 제거하고 정확히 하나일 때만 그 번호를 반환한다. 나머지는 None이다.",
     "def unique(numbers):",
     """    values = set(numbers)
    return next(iter(values)) if len(values) == 1 else None""",
     """assert unique([]) is None and unique([301,302]) is None
assert unique([101,101]) == 101""")

task("5. 일부러 약점을 둔 초안", "요일을 보지 않고 비고 숫자가 있으면 방 번호보다 우선한다. 각 행에서 고른 번호를 unique로 판정한다. 오류를 재현하기 위한 규칙이다.",
     "def draft(hits):",
     "    return unique([r[4] if r[4] is not None else r[3] for r in hits])",
     """assert draft([rows[4]]) == 999
assert draft(rows[2:4]) is None
assert draft([rows[0]]) == 101""")

task("6. 검토 역할", "받은 행 안에서 요일과 과목이 맞는 방 번호만 unique에 넘긴다. (검토한 답, 초안 변경 여부)를 반환한다. 원본 전체와 정답표는 읽지 않는다.",
     "def review(q, hits, proposed):",
     """    checked = unique([r[3] for r in hits if r[1:3] == q])
    return checked, checked != proposed""",
     """assert review(("금","수학"),[rows[4]],999) == (None,True)
assert review(questions[3],rows[2:4],301) == (None,True)
assert review(questions[4],[rows[4]],999) == (401,True)
assert review(questions[5],[rows[0]],101) == (None,True)
assert review(questions[3],[rows[2]],301) == (301,False)
assert review(questions[0],[],101) == (None,True)""")

task("7. 실행 기록 만들기", "검색과 초안을 실행하고 check가 참일 때만 검토한다. (행 ID 목록, 초안, 최종 답, 검색 수, 검토 수)를 반환한다.",
     "def run(q, data, retry, check):",
     """    hits, n = retrieve(q, data, retry)
    proposed = draft(hits)
    final = review(q, hits, proposed)[0] if check else proposed
    return [r[0] for r in hits], proposed, final, n, int(check)""",
     """assert run(questions[3],rows,True,True) == (["R3","R4"],None,None,2,1)
assert run(questions[4],rows,False,True) == (["R5"],999,401,1,1)
assert run(questions[5],rows,False,False) == (["R1"],101,101,1,0)""")

task("8. 틀린 질문 찾기", "기록의 최종 답과 정답을 대조한다. 번호는 1부터 세고 길이가 다르면 ValueError를 낸다.",
     "def wrong(records, targets):",
     """    return [i for i, (record, target) in enumerate(zip(records, targets, strict=True), 1)
            if record[2] != target]""",
     """logs = [[run(q, rows, *mode) for q in questions] for mode in modes]
assert [wrong(log,gold) for log in logs] == [[4,5,6],[5,6],[4],[]]
try:
    wrong(logs[0],gold[:-1])
except ValueError:
    pass
else:
    raise AssertionError("길이 불일치")""")

task("9. 비용 계산", "검색 한 번은 1, 초안 한 번은 1, 검토 한 번은 fee단위다. (검색 수, 검토 수, 총비용)을 반환한다.",
     "def cost(records, fee=2):",
     """    searches = sum(r[3] for r in records)
    checks = sum(r[4] for r in records)
    return searches, checks, searches + len(records) + fee*checks""",
     """assert [cost(log) for log in logs] == [(6,0,12),(7,0,13),(6,6,24),(7,6,25)]
assert cost([logs[3][3],logs[0][0]],3) == (3,1,8)
assert cost(logs[3],1) == (7,6,19)
for mode, log in zip(modes, logs, strict=True):
    print(mode, len(log)-len(wrong(log,gold)), cost(log))""")

task("10. 처음부터 정확하게 조회하기", "첫 검색을 exact로 바꾼다. 한 번 검색한 뒤 방 번호만 읽어 판정한다. 추가 검토 없이 7번과 같은 모양으로 기록한다.",
     "def direct(q, data):",
     """    hits = exact(q, data)
    result = unique([r[3] for r in hits])
    return [r[0] for r in hits], result, result, 1, 0""",
     """direct_log = [direct(q,rows) for q in questions]
assert wrong(direct_log,gold) == [] and cost(direct_log) == (6,0,12)
assert direct(questions[3],rows) == (["R3","R4"],None,None,1,0)
assert direct(questions[5], extra) == (["R6"],505,505,1,0)
print(cost(direct_log))

# 한 역할이 같은 판정 규칙을 사용하면 검토를 거친 답과 일치하는가?
for retry in (False, True):
    for question in questions:
        hits, _ = retrieve(question, rows, retry)
        single = unique([r[3] for r in hits if r[1:3] == question])
        assert single == run(question, rows, retry, True)[2]
assert run(questions[5],extra,False,True)[2] is None
assert run(questions[5],extra,True,True)[2] == 505""")

CELLS.append(("md", """## 결과를 다시 읽기

검토자가 규칙을 한 번 더 적용하는 대신 초안 함수 자체에서 같은 규칙을 쓰면 답이 달라질까? 직접 조회가 모든 자료에서 가장 저렴하다고 말할 수 있을까?

<details><summary>해설</summary>

검토자는 전달받은 행에서 답을 다시 계산한다. 같은 행과 규칙을 초안에 쓰면 같은 답이 나온다. 이번 차이는 검토 규칙의 효과까지 포함한다. 직접 조회는 정규화된 두 입력을 이미 알고 정확한 검색이 가능하며 검색 단가가 같다는 가정에 의존한다.
</details>"""))
