"""23장 표 기반 시간차 학습 문제와 해설."""

CELLS = [
    ("md", """# 23장 · 운행 기록에서 정책 배우기

1~3번은 첫 배송 지도, 4번부터는 넓은 길과 좁은 길을 사용한다. 첫 행동의 보상은 0이다.
넓은 길은 5점, 좁은 길은 0번 행동 6점과 1번 행동 −14점이다.
예상값을 먼저 적고 빈칸을 순서대로 채운다. 마지막에는 커널을 재시작해 전체 실행한다. 권장 시간 150분."""),
    ("md", """## 1. 리턴 복원

보상 목록에서 각 시점의 리턴을 원래 순서대로 반환한다.

<details><summary>힌트</summary>

끝에서 출발하고 마지막에 목록을 뒤집는다.

</details>"""),
    ("todo", """def returns(rewards, gamma):
    return ...""", """def returns(rewards, gamma):
    g, out = 0, []
    for r in reversed(rewards):
        g = r + gamma*g
        out.append(g)
    return out[::-1]"""),
    ("run", """assert [round(x,2) for x in returns([0,0,8],0.8)]==[5.12,6.4,8]
assert returns([-1,3,2],0)==[-1,3,2]
assert returns([1,2],0.5)==[2,2] and returns([],1)==[]
print("통과")"""),
    ("sol", """실제 보상열만 사용하므로 V가 틀려도 이 계산은 변하지 않는다."""),
    ("md", """## 2. TD 목표

실제 과제 종료를 나타내는 ended를 사용한다. 외부 기록 중단은 False다.

<details><summary>힌트</summary>

종료 시점에도 마지막 보상은 남는다.

</details>"""),
    ("todo", """def td_target(r, next_v, gamma, ended):
    return ...""", """def td_target(r, next_v, gamma, ended):
    return r if ended else r + gamma*next_v"""),
    ("run", """assert td_target(-3,20,.8,True)==-3
assert td_target(8,20,0.8,True)==8
assert td_target(0,5,0.8,False)==4
assert td_target(-2,4,0.5,False)==0
print("통과")"""),
    ("sol", """종료 뒤의 미래 가치는 0이다. 단순 중단이면 다음 상태의 추정값을 포함한다."""),
    ("md", """## 3. 한 번 갱신

기존 값 old에서 목표 y 쪽으로 차이의 alpha만큼 움직인다.

<details><summary>힌트</summary>

학습률이 1이면 새 값은 목표와 같다.

</details>"""),
    ("todo", """def update(old, y, alpha):
    return ...""", """def update(old, y, alpha):
    return old + alpha*(y-old)"""),
    ("run", """assert update(2,4,0.25)==2.5
assert abs(update(2,5.12,0.25)-2.78)<1e-9
assert update(4,-2,1)==-2
print("통과")"""),
    ("sol", """같은 시작점에서 MC는 2.78, TD는 2.5다. 두 결과를 연속으로 적용하지 않는다."""),
    ("md", """## 4. SARSA의 다음 값

다음 상태에서 실제로 실행할 행동 번호 b가 주어진다. 그 행동의 값을 읽는다.

<details><summary>힌트</summary>

최댓값을 찾을 필요가 없다.

</details>"""),
    ("todo", """def sampled(values, b):
    return ...""", """def sampled(values, b):
    return values[b]"""),
    ("run", """assert sampled([6,-14],1)==-14
assert sampled([2,3,1],0)==2
print("통과")"""),
    ("sol", """뽑힌 행동의 현재 추정값을 읽는다. 아직 받지 않은 다음 보상을 들여다보지 않는다."""),
    ("md", """## 5. 두 방법의 분기

method가 SARSA이면 sampled를, Q-learning이면 최선의 다음 행동 가치를 사용한다.

<details><summary>힌트</summary>

모든 값이 음수여도 그중 큰 값을 고른다.

</details>"""),
    ("todo", """def future(method, values, b):
    return ...""", """def future(method, values, b):
    if method == "SARSA":
        return sampled(values,b)
    return max(values)"""),
    ("run", """assert future("SARSA",[6,-14],1)==-14
assert future("Q-learning",[6,-14],1)==6
assert future("Q-learning",[-5,-2],0)==-2
print("통과")"""),
    ("sol", """다음 행동의 값이 최댓값이면 두 방법은 같은 숫자를 반환한다."""),
    ("md", """## 6. 같은 전이로 비교

비종료 전이에서 두 방법의 새 Q를 (SARSA, Q-learning) 순서로 반환한다. 두 방법은 같은 old에서 출발한다.

<details><summary>힌트</summary>

4~5번의 결과는 미래 항이다. 현재 보상과 할인도 반영한다.

</details>"""),
    ("todo", """def pair(old, r, gamma, values, b, alpha):
    return ...""", """def pair(old, r, gamma, values, b, alpha):
    return tuple(update(old, td_target(r, future(m,values,b), gamma, False), alpha)
                 for m in ("SARSA","Q-learning"))"""),
    ("run", """assert pair(3,-1,.5,[-4,-2],0,.5)==(0,.5)
assert pair(2,0,1,[6,-14],1,0.25)==(-2,3)
assert pair(2,0,1,[6,-14],0,0.25)==(3,3)
assert pair(0,1,0.5,[4,8],0,1)==(3,5)
print("통과")"""),
    ("sol", """실패 행동을 택한 예에서 두 목표의 차이는 20이다. 학습률이 0.25이면 새 추정값의 차이는 5다."""),
    ("md", """## 7. 탐험 비용

정확한 배송이 단독 1등인 N에서 탐험 비율 eps가 주어질 때 기대 보상을 반환한다.

<details><summary>힌트</summary>

탐험 중 두 행동이 같은 확률로 뽑힌다.

</details>"""),
    ("todo", """def narrow(eps):
    return ...""", """def narrow(eps):
    return 6*(1-eps/2) - 14*eps/2"""),
    ("run", """assert narrow(0)==6 and abs(narrow(0.1)-5)<1e-9 and narrow(0.2)==4 and narrow(1)==-4
print("통과")"""),
    ("sol", """탐험 비율 0.1이 경계다. 이는 N에 이미 도착했다는 조건에서의 값이다."""),
    ("md", """## 8. 고정 정책 평가

학습 후 탐험 없이 S에서 한 번 출발한다. 동점은 0번을 선택한다. Q가 예측한 값이 아니라 실제 받은 점수를 반환한다.

<details><summary>힌트</summary>

S의 행동 번호는 넓은 길 0, 좁은 길 1이다.

</details>"""),
    ("todo", """def evaluate(q):
    return ...""", """def evaluate(q):
    if q["S"][0] >= q["S"][1]:
        return 5
    return 6 if q["N"][0] >= q["N"][1] else -14"""),
    ("run", """assert evaluate({"S":[-2,-1],"N":[-4,-3]})==-14
assert evaluate({"S":[2,2],"N":[0,0]})==5
assert evaluate({"S":[0,1],"N":[2,2]})==6
assert evaluate({"S":[1,3],"N":[0,1]})==-14
print("통과")"""),
    ("sol", """평가 중 Q는 바꾸지 않는다. N에서 예상 순위가 틀렸다면 고정 정책도 실패한다."""),
    ("md", """## 9. 반복 실험 집계

아래 train은 앞서 작성한 함수를 사용한다. runs는 (Q 표, 주문 점수 목록)의 리스트다. 각 실행의 주문 수는 같다. (학습 중 주문당 평균, 전체 오배송 건수, 고정 평가 평균)을 반환한다.

<details><summary>힌트</summary>

실패는 합계이고 다른 두 항은 평균이다.

</details>"""),
    ("run", """from random import Random
from statistics import mean

def choose(values, eps, rng):
    if rng.random() < eps:
        return rng.randrange(len(values))
    return rng.choice([i for i, x in enumerate(values) if x == max(values)])

def train(method, seed, episodes=500, eps=0.2, alpha=0.1):
    rng = Random(seed)
    q = {"S": [0.0, 0.0], "W": [0.0], "N": [0.0, 0.0]}
    scores = []
    for _ in range(episodes):
        a = choose(q["S"], eps, rng)
        state = ("W", "N")[a]
        b = choose(q[state], eps, rng)
        target = future(method, q[state], b)
        q["S"][a] = update(q["S"][a], target, alpha)
        reward = {"W": (5,), "N": (6, -14)}[state][b]
        q[state][b] = update(q[state][b], reward, alpha)
        scores.append(reward)
    return q, scores"""),
    ("todo", """def summary(runs):
    return ...""", """def summary(runs):
    return (mean(mean(scores) for q,scores in runs),
            sum(scores.count(-14) for q,scores in runs),
            mean(evaluate(q) for q,scores in runs))"""),
    ("run", """sample = [({"S":[1,0],"N":[6,-14]},[5,5]),({"S":[0,1],"N":[6,-14]},[6,-14])]
assert summary(sample)==(0.5,1,5.5)
assert summary(sample*2)==(0.5,2,5.5)
print("통과")"""),
    ("sol", """두 번째 실행은 탐험 중 한 번 실패했지만 평가 때는 성공한다. 같은 실행들을 두 번 넣으면 실패 합계만 두 배다."""),
    ("md", """## 10. 조건 변경

두 방법에 시드 0부터 n−1까지 같은 예산을 배정한다. 각 방법 이름을 키로 하고 summary 결과를 값으로 하는 딕셔너리를 반환한다.

<details><summary>힌트</summary>

먼저 n=3, episodes=10으로 인자 전달을 점검한다.

</details>"""),
    ("todo", """def compare(eps, n=100, episodes=500):
    return ...""", """def compare(eps, n=100, episodes=500):
    return {m:summary([train(m,seed,episodes,eps) for seed in range(n)])
            for m in ("SARSA","Q-learning")}"""),
    ("run", """for eps in (0,0.1,0.2,0.4):
    result = compare(eps)
    print(eps,result)
    if eps==0.2:
        assert result["SARSA"][1]==1070 and result["Q-learning"][1]==2655
assert compare(0.1,3,10)["SARSA"]==summary([train("SARSA",s,10,0.1) for s in range(3)])
print("통과")"""),
    ("sol", """탐험이 0이면 다음 행동은 항상 최댓값을 주므로 같은 시드에서 두 목표가 같다. 0.2에서는 학습 중 평균과 고정 평가 평균에서 순위가 달라진다."""),
    ("md", """## 결과 보고

각 방법의 주문당 평균, 오배송 비율(오배송 건수 / 전체 학습 주문 수), 고정 평가 평균을 표로 정리한다.
훈련 중 오배송과 훈련 후 점수 중 어느 쪽을 더 중요하게 볼지 밝히고, 다른 환경에 적용하기 전에 확인할 조건 두 가지를 쓴다."""),
]
