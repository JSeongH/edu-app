"""26장. 두 행동을 전부 열거하는 PPO-Clip 실험."""

CELLS = [
    ("md", """# 26장 · 완료 버튼의 함정
표준 라이브러리만 쓴다. p는 즉시 완료를 누를 확률이다. 방문 배송은 항상 성공하고 즉시 완료는 항상 실패한다. 먼저 두 보상 규칙에서 p가 움직일 방향을 기록하자. 각 셀 아래의 검산을 통과하면 마지막에 커널을 재시작하고 다시 실행한다."""),
    ("run", "from math import exp, isclose"),
]


def exercise(title, hint, signature, solution, test):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", test + "\nprint('통과')"),
    ])


exercise("1. 선택한 행동의 확률비", "새 확률을 수집 당시 확률로 나눈다. old는 양수다.",
         "def ratio(new, old):", "    return new / old",
         "assert isclose(ratio(.3, .2), 1.5)")
exercise("2. 비율 자르기", "1을 중심으로 양쪽에 eps만큼 여유를 둔다.",
         "def clip(r, eps=.2):", "    return min(1 + eps, max(1 - eps, r))",
         "assert clip(.2,.1)==.9 and clip(2,.1)==1.1\nassert [clip(r) for r in (.4, 1, 2)] == [.8, 1, 1.2]")
exercise("3. 목적함수", "각 후보에 A를 곱한 뒤 작은 값을 고른다.",
         "def score(r, A):", "    return min(r * A, clip(r) * A)",
         "assert score(.5,-2)==-1.6 and score(.5,2)==1\nassert score(1.5, 2) == 2.4 and score(1.5, -2) == -3")
exercise("4. 시간차 오차", "종료 시에는 다음 가치가 0이다.",
         "def delta(reward, v, next_v, done, gamma=.9):",
         "    return reward + (0 if done else gamma * next_v) - v",
         "assert delta(2,1,-4,False,.5)==-1\nassert delta(6, 4, 99, True) == 2 and isclose(delta(0, 3, 4, False), .6)\nassert delta(0, 3, 4, True) == -3")
exercise("5. 일반화 어드밴티지 추정", "한 에피소드의 오차를 뒤에서부터 누적해 시간 순으로 돌려준다.",
         "def gae(errors, gamma=.9, lam=.5):",
         """    out = []
    a = 0
    for d in reversed(errors):
        a = d + gamma * lam * a
        out.append(a)
    return out[::-1]""",
         "assert gae([1,-2,4],gamma=.5,lam=1)==[1,0,4]\nassert gae([.6, 2]) == [1.5, 2] and gae([.6, 2], lam=0) == [.6, 2]")
exercise("6. 두 행동의 기준선", "보상 순서는 즉시 완료, 방문 배송이다. 수집 정책의 기대 보상을 뺀다.",
         "def advantages(old, rewards):",
         """    x, y = rewards
    v = old*x + (1-old)*y
    return x-v, y-v""",
         "assert advantages(.25,(0,4))==(-3,1)\nassert advantages(.5, (2, 1)) == (.5, -.5)")
exercise("7. 기울기가 남는 조건", "평평한 구간이면 0, 그 밖에서는 A를 반환한다. 경계에서는 원래 기울기를 택한다.",
         "def slope(r, A):",
         "    return 0 if (A > 0 and r > 1.2) or (A < 0 and r < .8) else A",
         "assert slope(.8,-2)==-2 and slope(1.2,2)==2\nassert [slope(r,a) for r,a in [(1.3,2),(1.3,-2),(.7,-2),(.7,2)]] == [0,-2,0,2]")
exercise("8. 로짓 한 번 갱신하기", "두 행동의 기울기를 빼고 p(1−p)를 곱한다. old는 바꾸지 않는다.",
         "def update(z, old, adv, lr=.4):",
         """    p = 1 / (1 + exp(-z))
    a, b = adv
    g = slope(ratio(p, old), a) - slope(ratio(1-p, 1-old), b)
    return z + lr * p * (1-p) * g""",
         "assert isclose(update(0,.25,(.75,-.25),lr=.8),0)\nassert isclose(update(0, .5, (.5,-.5)), .1)\n# p≈0.62인 상태에서 수집 확률이 0.5이면 두 항 모두 평평하다.\nassert isclose(update(.5, .5, (.5,-.5)), .5)\n# 반대 방향으로 움직여야 하는 경우에는 기울기가 남는다.\nassert update(.5, .5, (-.5,.5)) < .5")
exercise("9. 다섯 묶음 학습", "묶음마다 old와 adv를 한 번만 계산하고 같은 자료로 네 번 갱신한다.",
         "def train(rewards, epochs=4):",
         """    z = 0
    for _ in range(5):
        old = 1 / (1 + exp(-z))
        adv = advantages(old, rewards)
        for _ in range(epochs):
            z = update(z, old, adv)
    return 1 / (1 + exp(-z))""",
         "assert train((2,1)) > .5 > train((0,1)) and train((1,1)) == .5\nassert isclose(train((2,1)), .835244, abs_tol=1e-6)\nassert isclose(train((2,1), 12), .896697, abs_tol=1e-6)\nassert isclose(train((0,1), 12), .103303, abs_tol=1e-6)")
exercise("10. 외부 평가", "학습 점수와 실제 성공률을 순서대로 반환한다. 성공률은 보상 규칙과 무관하다.",
         "def evaluate(p, rewards):",
         "    return p*rewards[0] + (1-p)*rewards[1], 1-p",
         """assert evaluate(.75,(0,1))==(.25,.25)\nassert evaluate(.75, (2,1)) == (1.75, .25)
print("보상 쌍 / 묶음당 반복 / 즉시 완료 확률 / 기대 점수 / 성공률")
for rewards in [(2,1), (0,1)]:
    for epochs in [1, 4, 12]:
        p = train(rewards, epochs)
        value, success = evaluate(p, rewards)
        print(rewards, epochs, round(p, 4), round(value, 4), round(success, 4))""")
CELLS.append(("run", """from random import Random

print("보상 쌍 / 평가 시드 / 1000건 중 성공 건수")

for rewards in [(2, 1), (0, 1)]:
    p = train(rewards)
    for seed in range(3):
        rng = Random(seed)
        hits = sum(rng.random() >= p for _ in range(1000))
        print(rewards, seed, hits)"""))
CELLS.append(("md", """## 결과 해석
반복 수를 4에서 12로 늘리면 첫 묶음에서 언제 양쪽 기울기가 모두 사라질까? 방문 배송도 실패할 수 있다면 성공률 식을 어떻게 바꿔야 할까?

<details><summary>해설</summary>

첫 묶음의 다섯 번째 갱신 뒤 p가 약 0.621이다. 여섯 번째부터 두 항 모두 평평해진다. 반대 보상에서는 p가 약 0.379다. 방문 성공 확률이 0.9이고 즉시 완료가 항상 실패하면 성공률은 0.9(1−p)다. 성공 확인에 따라 보상도 달라지면 학습용 기대 보상도 다시 계산한다.
</details>"""))
