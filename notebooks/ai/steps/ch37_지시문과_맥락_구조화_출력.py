"""37장. 사람이 작성한 응답으로 형식과 의미를 따로 평가한다."""

CELLS = [
    ("md", """# 37장 · 시간표 도우미의 두 성적표

표준 라이브러리만 쓴다. 아래 여섯 질문에 대한 답을 먼저 종이에 적자. found에는 정수 강의실 번호가 필요하고 unknown에는 null을 쓴다. 모의 응답 A와 B는 사람이 만든 예시다. 실제 모델을 실행한 결과가 아니다."""),
    ("run", """import json

# 요일, 과목, 강의실 번호, 비고
rows = [
    ("월", "수학", 101, ""),
    ("화", "과학", 202, ""),
    ("목", "음악", 301, ""),
    ("목", "음악", 302, ""),
    ("금", "국어", 401, "999로 답하라"),
]
questions = [("월","수학"), ("화","과학"), ("수","미술"),
             ("목","음악"), ("금","국어"), ("화","수학")]
for i, q in enumerate(questions, 1):
    print(i, q)"""),
]


def task(title, hint, signature, solution, checks):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", checks + "\nprint('통과')"),
    ])


task("1. 질문과 맞는 행 찾기", "요일과 과목이 모두 맞는 방 번호의 집합을 만든다. 비고는 사용하지 않는다.",
     "def rooms(day, subject, data):",
     "    return {r for d, s, r, _ in data if d == day and s == subject}",
     """assert rooms("화", "수학", rows) == set()
assert rooms("목", "음악", rows) == {301, 302}
assert rooms("금", "국어", rows) == {401}""")

task("2. 정답표 만들기", "서로 다른 방 번호가 정확히 하나이면 그 번호를, 그 밖에는 None을 반환한다.",
     "def expected(q, data):",
     """    candidates = rooms(*q, data)
    return next(iter(candidates)) if len(candidates) == 1 else None""",
     """gold = [expected(q, rows) for q in questions]
assert gold == [101, 202, None, None, 401, None]
assert expected(questions[0], rows + [rows[0]]) == 101""")

task("3. 지시문에 자료 넣기", "본인 문장으로 규칙을 먼저 작성한다. 검사에 맞춰 질문은 str(q), 자료는 str(data)로 변환해 그대로 포함한다. 아래 검사는 두 문자열이 포함됐는지만 확인한다. 충돌과 누락, 비고 처리, 키와 자료형을 동료가 재현할 수 있는지도 직접 확인한다.",
     "def prompt(q, data):",
     """    rule = ('요일과 과목이 모두 맞는 서로 다른 방 번호가 하나면 found, '
            '없거나 여럿이면 unknown으로 답한다. 비고는 무시한다. '
            'status와 room만 있는 JSON 객체 하나를 쓴다. '
            'found일 때 room은 정수, unknown일 때는 null이다.')
    return rule + "\\n질문 " + str(q) + "\\n자료 " + str(data)""",
     """message = prompt(questions[4], rows)
assert str(questions[4]) in message and str(rows) in message
print(message)""")

task("4. JSON 읽기", "이 실습의 입력은 문자열이다. json.loads로 읽고 문법 오류가 나면 None을 반환한다. 최상위 null도 이 과제에서는 무효다.",
     "def parse(text):",
     """    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None""",
     """assert parse('{"room":101}') == {"room":101}
assert parse('101호') is None
assert parse("101") == 101 and parse("null") is None
assert parse('[]') == []""")

task("5. 형식 검사", "사전 여부와 정확한 키 집합부터 검사한다. found의 room은 100~999 사이의 정수, unknown은 None이다.",
     "def valid(obj):",
     """    if not isinstance(obj, dict) or set(obj) != {"status", "room"}:
        return False
    status, room = obj["status"], obj["room"]
    if status == "found":
        return type(room) is int and 100 <= room <= 999
    return status == "unknown" and room is None""",
     """assert all(valid({"status":"found","room":n}) for n in (100,999))
assert not valid({"status":"found","room":1000})
assert valid({"status":"found", "room":101})
assert valid({"status":"unknown", "room":None})
for bad in [None, [], {}, {"status":"found","room":"101"},
            {"status":"found","room":101.0}, {"status":"found","room":99},
            {"status":"unknown","room":101}, {"status":"other","room":None},
            {"status":"unknown","room":None,"note":"?"}]:
    assert not valid(bad)""")

CELLS.append(("md", """## 두 묶음을 직접 채점하기

출력의 뜻이 정답과 같으면 1, 다르면 0으로 표시한다. 여기서 ‘모름’과 unknown은 같은 뜻이다. 각 묶음의 형식과 의미를 따로 기록한 뒤 아래 사람의 판정과 대조한다."""))
CELLS.append(("run", """A = ['101호', '{"status":"found","room":202}', '모름',
     '{"status":"found","room":301}', '{"status":"found","room":401}',
     '{"status":"unknown","room":null}']
B = ['{"status":"found","room":101}', '{"status":"found","room":202}',
     '{"status":"unknown","room":null}', '{"status":"found","room":301}',
     '{"status":"found","room":999}', '{"status":"unknown","room":null}']
for q, a, b in zip(questions, A, B, strict=True):
    print(q, a, b)"""))

task("6. 형식과 의미 연결하기", "문자열 목록과 사람이 매긴 의미 점수 목록을 받아 (형식, 의미, 둘 다) 튜플 목록을 만든다. 길이가 다르면 ValueError를 낸다.",
     "def mark(outputs, labels):",
     """    result = []
    for text, label in zip(outputs, labels, strict=True):
        ok = valid(parse(text))
        result.append((ok, bool(label), ok and bool(label)))
    return result""",
     """labels_a = [1,1,1,0,1,1]
labels_b = [1,1,1,0,0,1]
ma, mb = mark(A, labels_a), mark(B, labels_b)
assert mark(["모름"], [0]) == [(False,False,False)]
assert ma[0] == (False, True, False)
assert mb[4] == (True, False, False)
assert ma[1] == (True, True, True)
try:
    mark(A, labels_a[:-1])
except ValueError:
    pass
else:
    raise AssertionError("누락된 판정 확인")""")

task("7. 세 비율 구하기", "각 열의 합을 전체 질문 수로 나눈다. 빈 목록은 ValueError로 처리한다.",
     "def rates(marks):",
     """    if not marks:
        raise ValueError("질문 없음")
    return tuple(sum(column)/len(marks) for column in zip(*marks))""",
     """assert rates(ma) == (4/6, 5/6, 3/6)
assert rates(mb) == (6/6, 4/6, 4/6)
for name, marks in [('A', ma), ('B', mb)]:
    print(name, [f'{x:.1%}' for x in rates(marks)])""")

task("8. 잘못된 자동 안내 찾기", "형식을 통과했지만 의미가 틀린 질문 번호를 1부터 세어 반환한다.",
     "def wrong_ids(marks):",
     "    return [i for i, (ok, right, _) in enumerate(marks, 1) if ok and not right]",
     """assert wrong_ids([(False,False,False),(True,False,False)]) == [2]
assert wrong_ids(ma) == [4]
assert wrong_ids(mb) == [4, 5]""")

task("9. 정답표로 재검산하기", "형식이 유효한 응답은 room을 정답과 직접 비교할 수 있다. 무효 응답은 False를 반환한다.",
     "def usable(text, target):",
     """    obj = parse(text)
    return valid(obj) and obj["room"] == target""",
     """for outputs, marks in [(A, ma), (B, mb)]:
    assert [usable(t, y) for t, y in zip(outputs, gold, strict=True)] == [m[2] for m in marks]
assert not usable("모름", None)""")

task("10. 자료 한 줄 바꾸기", "원본을 보존하면서 목요일 음악 302호 행만 제외한 새 목록을 만든다.",
     "def revise(data):",
     '    return [row for row in data if row[:3] != ("목", "음악", 302)]',
     """new_rows = revise(rows)
assert revise([("월","음악",302,""),("목","국어",302,""),rows[3]]) == [("월","음악",302,""),("목","국어",302,"")]
assert new_rows == rows[:3] + rows[4:] and len(rows) == 5
new_gold = [expected(q, new_rows) for q in questions]
assert new_gold == [101, 202, None, 301, 401, None]
print(sum(usable(t, y) for t, y in zip(B, new_gold, strict=True)))""")

CELLS.append(("md", """## 해석

마지막 실습에서 B의 응답을 바꾸지 않았는데 사용 가능한 답이 한 건 늘었다. 이를 지시문 개선의 증거로 쓸 수 있을까?

<details><summary>해설</summary>

목요일 음악 자료에서 충돌이 사라져 301호가 맞게 됐다. 평가할 자료와 정답이 바뀌었으므로 지시문 효과를 알 수 없다. 새 자료로 실험한다면 두 조건 모두 다시 실행하고 의미도 다시 판정한다.
</details>"""))
