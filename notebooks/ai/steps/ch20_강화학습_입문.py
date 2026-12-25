"""배송 경로를 비교하는 20장 문제지와 해설의 공통 원본."""

CELLS = [
    ("md", """# 20장 실습 · 배송 정책을 평가하자

가까운 길은 즉시 4점, 먼 길은 S에서 A, B를 거쳐 세 번째 행동에 8점이다.
실패하면 마지막 점수만 0이다. 기본 할인율은 0.8이고 별도 지시가 없으면 성공은 확실하다.
각 문제에서 먼저 결과를 예상하고 빈칸을 채운 뒤 바로 아래 점검 셀을 실행한다.
함수는 뒤 문제에서 다시 쓴다. 마지막에는 커널을 재시작하고 모두 실행한다.
데이터 다운로드가 필요 없다. 권장 시간은 90분이다."""),
    ("run", """from math import isclose
near = [4]
far = [0, 0, 8]"""),
]


def exercise(title, prompt, hint, starter, solution, check, explanation):
    CELLS.extend([
        ("md", f"## {title}\n\n{prompt}\n\n<details><summary>힌트</summary>\n\n{hint}\n\n</details>"),
        ("todo", starter, solution),
        ("run", check + "\nprint('통과')"),
        ("sol", explanation),
    ])


exercise("1. 궤적 복원",
         "먼 길의 각 행동 직후에 받는 보상을 순서대로 리스트에 적는다. 종료 이후의 보상은 넣지 않는다.",
         "S에서 출발해 B에서 배송할 때까지 움직인 횟수를 센다.",
         "record = ...", "record = [0, 0, 8]",
         "assert record == far, '중간 이동에도 보상 한 칸씩 필요하다.'",
         "S에서 A, A에서 B까지는 0점이다. B에서 배송한 직후 8점을 받는다.")

exercise("2. 리턴 구하기",
         "임의 길이의 보상열을 받아 할인 리턴을 반환한다. 빈 리스트는 0으로 둔다.",
         "enumerate의 첫 번호가 첫 보상에 붙는 지수다.",
         "def total(rewards, gamma):\n    return ...",
         """def total(rewards, gamma):
    return sum(r * gamma ** i for i, r in enumerate(rewards))""",
         """assert total(near, 0) == 4, '첫 보상을 할인하지 않는다.'
assert total([], 0.8) == 0
assert isclose(total(far, 0.8), 5.12)
assert total([2, -2, 4], 0.5) == 2""",
         "현재 보상부터 지수 0, 1, 2를 붙인다. 음수인 비용도 같은 원칙을 따른다.")

exercise("3. 뒤에서 검산하기",
         "보상열을 뒤집어 순회하며 현재 리턴을 갱신한다. total을 부르지 않고 작성한다.",
         "종료 이후는 0이다. 현재 보상에 한 번 할인한 다음 리턴을 더한다.",
         "def reverse_total(rewards, gamma):\n    g = 0\n    for r in reversed(rewards):\n        g = ...\n    return g",
         """def reverse_total(rewards, gamma):
    g = 0
    for r in reversed(rewards):
        g = r + gamma * g
    return g""",
         """for path in (near, far, [1, -2, 5, 3], []):
    for gamma in (0, 0.8, 1):
        assert isclose(reverse_total(path, gamma), total(path, gamma))""",
         "먼 길에서 g는 8, 6.4, 5.12 순으로 바뀐다. 중간에 반올림하면 오차가 쌓인다.")

exercise("4. 행동과 환경의 확률",
         "먼 길을 택한 뒤 성공할 확률이 p다. 먼 길의 기대 리턴을 구한다.",
         "실패한 경우의 리턴은 0이다.",
         "def expected_far(p, gamma):\n    return ...",
         "def expected_far(p, gamma):\n    return p * total(far, gamma)",
         """assert isclose(expected_far(0.75, 0.8), 3.84)
assert expected_far(0.5, 1) == 4
assert expected_far(0, 1) == 0
for gamma, p in [(0.6, 1), (0.8, 1), (0.8, 0.75), (1, 0.5)]:
    print(gamma, p, round(expected_far(p, gamma), 3))""",
         "기대 리턴은 각각 2.88, 5.12, 3.84, 4다. 가까운 길은 4이므로 마지막은 동점이다.")

exercise("5. 동점 경계",
         "0 < gamma ≤ 1일 때 먼 길과 가까운 길이 같아지는 성공 확률을 계산한다. 1보다 큰 결과도 그대로 반환한다.",
         "성공했을 때의 리턴에 어떤 수를 곱해야 4가 되는가?",
         "def threshold(gamma):\n    return ...",
         "def threshold(gamma):\n    return total(near, gamma) / total(far, gamma)",
         """assert isclose(threshold(0.8), 0.78125)
assert threshold(0.5) == 2 and threshold(1) == 0.5""",
         "경계가 2이면 확률로 실현할 수 없다. 할인율이 0.5일 때는 반드시 성공해도 가까운 길이 유리하다.")

exercise("6. 이동 비용",
         "마지막 행동을 포함해 매번 비용 c를 뺀 새 보상열을 반환한다. 원본은 바꾸지 않는다.",
         "각 원소에서 비용을 먼저 빼고 나중에 리턴을 계산한다.",
         "def charge(path, c):\n    return ...",
         "def charge(path, c):\n    return [r - c for r in path]",
         """assert charge(near, 1) == [3]
assert charge(far, 2) == [-2, -2, 6]
assert far == [0, 0, 8] and near == [4]
assert isclose(total(charge(far, 1), 0.8), 2.68)""",
         "비용이 1이면 먼 길은 −1 − 0.8 + 0.64×7 = 2.68이다. 가까운 길의 3보다 낮다.")

exercise("7. 관측한 평균",
         "먼 길의 성공 여부 기록(1은 성공, 0은 실패)에서 표본 평균 리턴을 구한다. 기록은 한 건 이상이다.",
         "성공 비율을 4번 함수에 넣어 보자.",
         "def observed(flags, gamma):\n    return ...",
         "def observed(flags, gamma):\n    return expected_far(sum(flags) / len(flags), gamma)",
         """assert isclose(observed([1,1,0,1,0,1,1,1], 0.8), 3.84)
assert observed([0,1], 0.5) == 1""",
         "여덟 번 중 여섯 번 성공했다. 실제 성공 확률이 정확히 0.75라는 보장은 없다.")

exercise("8. 확률적 정책",
         "먼 길을 선택할 확률 q와 그 길에서 성공할 확률 p를 분리해 정책 전체의 기대 리턴을 구한다.",
         "가까운 길을 고를 확률은 1 − q다.",
         "def policy(q, p, gamma):\n    return ...",
         "def policy(q, p, gamma):\n    return (1-q)*total(near, gamma) + q*expected_far(p, gamma)",
         """assert isclose(policy(0.25, 0.75, 0.8), 3.96)
assert isclose(policy(.75, .25, 1), 2.5)
assert policy(0, 0, 1) == 4 and policy(1, 0, 1) == 0""",
         "정책이 두 길에 배분한 확률로 각각의 기대값을 평균한다. q와 p를 바꾸면 결과가 달라진다.")

exercise("9. 기록 중단",
         "실제로 끝난 에피소드만 기록에서 리턴을 계산한다. 외부 중단이면 전체 리턴을 관측하지 못했으므로 None을 반환한다.",
         "실패해 0점을 받은 기록과 아직 결과를 모르는 기록을 구별한다.",
         "def complete_return(path, ended):\n    return ...",
         "def complete_return(path, ended):\n    return total(path, 0.8) if ended else None",
         """assert isclose(complete_return(far, True), 5.12) and complete_return([4], False) is None
assert complete_return([0,0], False) is None
assert complete_return([0,0,0], True) == 0
assert complete_return(near, True) == 4""",
         "여기서는 관측 완료 여부만 표시한다. 긴 기록만 잘린다면 완료된 사례만 평균 내는 것도 편향을 만든다.")

exercise("10. 운영 기준",
         "행동당 1분, 할인 없이 한 경로를 반복한다. 끝낸 주문만 세어 (완료 건수, 총점)을 반환한다. 두 경로 모두 마지막에만 점수를 받는다.",
         "시간을 경로 길이로 나눈 몫을 쓴다.",
         "def report(path, minutes):\n    return ...",
         """def report(path, minutes):
    n = minutes // len(path)
    return n, n * sum(path)""",
         """assert report(near, 12) == (12, 48)
assert report(far, 12) == (4, 32)
assert report(far, 2) == (0, 0)
assert report(far, 5) == (1, 8)""",
         "건당 8점인 먼 길이 분당으로는 8/3점이다. 가까운 길은 건당 4점이지만 분당 4점이다.")

CELLS.append(("md", """## 최종 보고

주문당 점수와 분당 점수를 각각 중시할 때 추천하는 길을 적고, 추가로 추적할 운영 지표 하나와 그 이유를 쓴다.
마지막으로 4번에서 할인율 하나만 바꿔 선택이 달라지는지 확인한다."""))
