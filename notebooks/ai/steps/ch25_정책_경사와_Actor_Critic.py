"""25장 정책 경사 실습."""

CELLS = [
    ("md", """# 25장 · 행동 확률을 직접 학습하기

S에서 좁은 길을 고르면 a=1, N에서 정확하게 배송하면 b=1이다. 넓은 길은 5점, 좁은 길은 성공 6점, 실패 −14점이다.
표준 라이브러리만 사용한다. 150분 동안 예상 방향을 종이에 적고 빈칸을 순서대로 채운 뒤 커널을 재시작해 전체 실행한다."""),
    ("run", """from math import exp, log, isclose
from random import Random
from statistics import mean"""),
    ("md", """## 1. 확률로 바꾸기

로짓 하나를 시그모이드 확률로 바꾼다.

<details><summary>힌트</summary>

분모의 지수에 붙는 부호를 확인한다.

</details>"""),
    ("todo", """def sigmoid(x):
    return ...""", """def sigmoid(x):
    return 1 / (1 + exp(-x))"""),
    ("run", """assert sigmoid(0)==0.5 and isclose(sigmoid(log(3)),0.75)
print("통과")"""),
    ("sol", """x가 커지면 1의 확률도 커진다."""),
    ("md", """## 2. 경로별 확률

넓은 길, 좁은 길 성공, 좁은 길 실패의 확률을 이 순서로 튜플에 담는다.

<details><summary>힌트</summary>

좁은 길의 확률을 두 결과로 나눈다.

</details>"""),
    ("todo", """def paths(p,q):
    return ...""", """def paths(p,q):
    return 1-p,p*q,p*(1-q)"""),
    ("run", """assert paths(1,.25)==(0,.25,.75)
assert paths(0.5,0.75)==(0.5,0.375,0.125) and paths(0,1)==(1,0,0)
print("통과")"""),
    ("sol", """좁은 길 성공률 q에는 이미 N에 도착했다는 조건이 붙는다."""),
    ("md", """## 3. 정책 평가

각 경로의 확률과 보상을 이용해 기대 점수를 구한다.

<details><summary>힌트</summary>

점수는 순서대로 5, 6, −14다.

</details>"""),
    ("todo", """def objective(p,q):
    return ...""", """def objective(p,q):
    return (1-p)*5+p*(20*q-14)"""),
    ("run", """assert objective(0.5,0.5)==0.5 and isclose(objective(0.8,0.95),5) and objective(1,0)==-14
print("통과")"""),
    ("sol", """q가 0.95이면 두 경로가 동점이다."""),
    ("md", """## 4. 로그 확률 미분

뽑힌 행동 a와 1의 확률 p로 로짓에 대한 로그 확률 기울기를 구한다.

<details><summary>힌트</summary>

a=0일 때의 기울기는 음수다.

</details>"""),
    ("todo", """def grad(a,p):
    return ...""", """def grad(a,p):
    return a-p"""),
    ("run", """assert grad(1,0.75)==0.25 and grad(0,0.75)==-0.75
print("통과")"""),
    ("sol", """1이면 1−p, 0이면 −p다."""),
    ("md", """## 5. 상태 기준선

리턴 g에서 행동을 뽑기 전에 정한 기준선 c를 빼고 정책 상승 방향을 계산한다.

<details><summary>힌트</summary>

최소화 손실의 미분과 부호가 반대다.

</details>"""),
    ("todo", """def signal(a,p,g,c):
    return ...""", """def signal(a,p,g,c):
    return (g-c)*grad(a,p)"""),
    ("run", """assert isclose(signal(1,.75,2,6),-1)
assert signal(0,0.5,5,3)==-1 and isclose(signal(0,0.5,5,5.8),0.4)
print("통과")"""),
    ("sol", """5점을 받아도 기대보다 낮다면 고른 행동의 확률을 줄인다."""),
    ("md", """## 6. 두 단계 TD

첫 보상 0, 할인율 1이다. 갱신 전 출발점 가치와 다음 상태 가치, 최종 보상을 받아 두 TD 오차를 반환한다.

<details><summary>힌트</summary>

마지막 상태 이후에는 미래 항이 없다.

</details>"""),
    ("todo", """def td(start,nxt,r):
    return ...""", """def td(start,nxt,r):
    return nxt-start,r-nxt"""),
    ("run", """assert td(3,2,6)==(-1,4) and td(1,5,5)==(4,0)
print("통과")"""),
    ("sol", """출발점에서는 다음 상태의 현재 가치를 사용한다."""),
    ("md", """## 7. 엔트로피

로짓 x에서 베르누이 엔트로피 자체의 기울기를 구한다. β는 아직 곱하지 않는다.

<details><summary>힌트</summary>

자연로그를 사용하고 시그모이드 미분을 곱한다.

</details>"""),
    ("todo", """def entropy_grad(x):
    return ...""", """def entropy_grad(x):
    p = sigmoid(x)
    return -x*p*(1-p)"""),
    ("run", """assert isclose(entropy_grad(-log(3)),log(3)*.75*.25)
assert entropy_grad(0)==0 and isclose(entropy_grad(log(3)),-log(3)*0.75*0.25)
print("통과")"""),
    ("sol", """로짓이 양수면 기울기는 음수다."""),
    ("md", """## 8. 행위자 갱신

학습률 0.05로 x와 z를 갱신해 튜플로 반환한다. u와 w는 각각 출발점과 N에서 쓸 신호다. a가 0이면 z의 엔트로피 항도 적용하지 않는다.

<details><summary>힌트</summary>

좁은 길을 가지 않은 날에는 z를 그대로 반환한다.

</details>"""),
    ("todo", """def actor(x,z,a,b,u,w,beta):
    return ...""", """def actor(x,z,a,b,u,w,beta):
    x += 0.05*(u*grad(a,sigmoid(x))+beta*entropy_grad(x))
    if a:
        z += 0.05*(w*grad(b,sigmoid(z))+beta*entropy_grad(z))
    return x,z"""),
    ("run", """x,z = actor(0,0,1,0,-14,-14,0)
assert isclose(x,-0.35) and isclose(z,0.35)
assert actor(0,0,1,1,4,-2,0)==(.1,-.05)
assert actor(0,1,0,1,5,5,0.1)==(-0.125,1)
assert isclose(actor(1,1,1,1,0,0,0.1)[1],1+0.005*entropy_grad(1))
print("통과")"""),
    ("sol", """오배송은 좁은 길로 갈 확률을 낮추고 좁은 길에서 정확히 배송할 확률은 높인다."""),
    ("md", """## 9. 훈련 시드별 비교

아래 train은 (학습 평균, 최종 기대 점수, N 방문 수, 오배송 수)를 반환한다. 0부터 n−1까지 훈련해 네 열의 평균을 튜플로 반환한다.

<details><summary>힌트</summary>

zip(*runs)는 같은 위치의 값끼리 묶는다.

</details>"""),
    ("run", """def train(mode, seed, episodes=1000, beta=0.0):
    rng = Random(seed)
    x = z = 0.0
    v = {"S": 0.0, "W": 0.0, "N": 0.0}
    misses = visits = 0
    rewards = []
    for _ in range(episodes):
        p, q = sigmoid(x), sigmoid(z)
        a = int(rng.random() < p)
        b = int(rng.random() < q)
        state = "N" if a else "W"
        r = (6 if b else -14) if a else 5
        visits += a
        misses += int(r == -14)
        rewards.append(r)
        if mode == "MC":
            u, w = r, r
        elif mode == "MC-V":
            u, w = r - v["S"], r - v[state]
        else:
            u, w = td(v["S"],v[state],r)
        x, z = actor(x,z,a,b,u,w,beta)
        if mode != "MC":
            first = r if mode == "MC-V" else v[state]
            v["S"] += 0.1 * (first - v["S"])
            v[state] += 0.1 * (r - v[state])
    p, q = sigmoid(x), sigmoid(z)
    score = objective(p,q)
    return mean(rewards), score, visits, misses"""),
    ("todo", """def summary(mode,beta,n):
    return ...""", """def summary(mode,beta,n):
    runs = [train(mode,s,beta=beta) for s in range(n)]
    return tuple(mean(col) for col in zip(*runs))"""),
    ("run", """assert summary("MC",0,1)==train("MC",0)
for m,beta in [("MC",0),("MC-V",0),("AC",0),("AC",0.1)]:
    row = summary(m,beta,100)
    assert isclose(row[0],(5000+row[2]-20*row[3])/1000)
    print(m,beta,[round(x,3) for x in row])
assert isclose(summary("AC",0.1,100)[2],364.48)
print("통과")"""),
    ("sol", """각 정책의 기대 점수를 먼저 구하고 평균 낸다. 평균 p와 평균 q를 곱하면 개별 곱의 평균과 달라질 수 있다."""),
    ("md", """## 10. 오배송 비율

runs 전체의 N 방문당 오배송 비율을 구한다. 한 번도 N에 가지 않았으면 None을 반환한다.

<details><summary>힌트</summary>

개별 비율들의 단순 평균과 전체 건수의 비율을 구분한다.

</details>"""),
    ("todo", """def miss_rate(runs):
    return ...""", """def miss_rate(runs):
    visits = sum(row[2] for row in runs)
    return sum(row[3] for row in runs)/visits if visits else None"""),
    ("run", """assert miss_rate([(5,5,0,0)]) is None
assert isclose(miss_rate([(0,0,1,1),(0,0,9,0)]),0.1)
for beta in (0,0.1):
    print(beta,miss_rate([train("AC",s,beta=beta) for s in range(100)]))
print("통과")"""),
    ("sol", """AC에서 보너스를 더하면 평균 오배송 건수는 늘지만 방문당 비율은 약 2.09%에서 1.89%로 낮아진다."""),
    ("md", """## 결과 보고

네 조건의 결과를 비교하고 오배송 총량과 방문당 실패율 중 어느 지표가 운영 목적에 맞는지 적는다.
보너스 계수를 하나 더 정하고 같은 시드에서 방문 수와 오배송 비율을 비교한다."""),
]
