CELLS = [
    ("md", """# 21장 실습 · 추천 카드 세 장

카드 A, B, C의 번호는 0, 1, 2다. 두 시간 동안 표본 평균부터 반복 실험까지 진행한다. 빈칸을 순서대로 채우고 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체 실행한다. 외부 자료는 필요 없다."""),
    ("run", """from math import isclose, sqrt
from random import Random
from statistics import mean, stdev"""),
    ("md", """## 1. 한 번 갱신하기

n은 새 관측을 포함한 횟수다. 평균을 갱신하자.

<details><summary>힌트</summary>

이전 평균과 새 관측의 차이를 n으로 나누어 더한다.

</details>"""),
    ("todo", """def update(q, n, r):
    return ...""", """def update(q, n, r):
    return q + (r-q)/n"""),
    ("run", """assert update(0,1,1)==1 and isclose(update(0.5,3,1),2/3) and update(1,4,0)==0.75
print('통과')"""),
    ("sol", """이전 평균과 새 관측의 차이를 n으로 나누어 더한다."""),
    ("md", """## 2. 노출 수 세기

(카드 번호, 클릭) 목록에서 세 카드별 횟수와 평균을 리스트 두 개의 튜플로 반환한다. 노출이 없으면 평균 칸은 0으로 둔다.

<details><summary>힌트</summary>

클릭하지 않은 노출은 횟수에 포함하고 아예 보여 주지 않은 카드는 그대로 둔다.

</details>"""),
    ("todo", """def estimate(log):
    return ...""", """def estimate(log):
    n, q = [0]*3, [0.0]*3
    for a, r in log:
        n[a] += 1
        q[a] = update(q[a], n[a], r)
    return n, q"""),
    ("run", """assert estimate([(0,1),(1,0),(0,0)]) == ([2,1,0],[0.5,0,0])
assert estimate([(2,1)]) == ([0,0,1],[0,0,1])
print('통과')"""),
    ("sol", """클릭하지 않은 노출은 횟수에 포함하고 아예 보여 주지 않은 카드는 그대로 둔다."""),
    ("md", """## 3. 첫 관측의 영향

A 성공, B 실패, C 실패 뒤에 A만 7번 더 보여 주고 모두 실패했다. 총 10번의 기록을 손으로 적고 이때 A의 평균을 반환한다. extra는 첫 성공 이후 추가 실패 횟수다.

<details><summary>힌트</summary>

A의 평균은 양수다. 탐욕 정책에서는 다른 두 카드가 다시 선택되지 않는다.

</details>"""),
    ("todo", """def after_failures(extra):
    return ...""", """def after_failures(extra):
    return 1 / (1 + extra)"""),
    ("run", """assert after_failures(7)==0.125 and after_failures(99)==0.01
print('통과')"""),
    ("sol", """A의 평균은 양수다. 탐욕 정책에서는 다른 두 카드가 다시 선택되지 않는다."""),
    ("md", """## 4. 탐험 확률

카드 k개 중 m개가 공동 1등일 때 특정 1등 카드 한 장의 선택 확률을 반환한다.

<details><summary>힌트</summary>

활용 몫은 공동 1등끼리 나누고 탐험 몫은 모든 카드가 나눈다.

</details>"""),
    ("todo", """def leader(k, m, eps):
    return ...""", """def leader(k, m, eps):
    return (1-eps)/m + eps/k"""),
    ("run", """assert isclose(leader(4,4,.2),.25)
assert isclose(leader(3,2,0.3),0.45) and isclose(leader(3,1,0.1),14/15) and leader(4,2,1)==0.25
print('통과')"""),
    ("sol", """활용 몫은 공동 1등끼리 나누고 탐험 몫은 모든 카드가 나눈다."""),
    ("md", """## 5. 누적 후회

카드별 선택 횟수와 참확률로 누적 후회를 계산한다.

<details><summary>힌트</summary>

숨은 확률은 평가할 때만 쓴다.

</details>"""),
    ("todo", """def loss(counts, rates):
    return ...""", """def loss(counts, rates):
    return sum(n*(max(rates)-p) for n,p in zip(counts,rates))"""),
    ("run", """assert isclose(loss([1,0,3],[.2,.9,.4]),2.2)
assert isclose(loss([2,5,3],[0.45,0.6,0.5]),0.6) and loss([2,3],[1,0])==3
print('통과')"""),
    ("sol", """숨은 확률은 평가할 때만 쓴다."""),
    ("md", """## 6. 균등 선택의 기준선

매번 균등하게 고를 때 전체 기대 후회를 구한다.

<details><summary>힌트</summary>

한 번의 기대 보상이 모든 행동의 단순 평균이다.

</details>"""),
    ("todo", """def uniform_loss(rates, rounds):
    return ...""", """def uniform_loss(rates, rounds):
    return rounds * (max(rates)-mean(rates))"""),
    ("run", """assert isclose(uniform_loss([0.45,0.6,0.5],200), 50/3) and uniform_loss([0.5,0.5],100)==0
print('통과')"""),
    ("sol", """한 번의 기대 보상이 모든 행동의 단순 평균이다."""),
    ("md", """## 7. 카드 고르기

미노출 카드가 있으면 가장 작은 번호를 고른다. 이후 rng.random() < eps면 rng.randrange로 전체에서, 아니면 rng.choice로 최고 평균 번호 목록에서 균등 선택한다.

<details><summary>힌트</summary>

동점 처리에도 무작위 추첨을 쓴다. 카드의 실제 클릭률은 입력에 없다.

</details>"""),
    ("todo", """def choose(counts, q, eps, rng):
    return ...""", """def choose(counts, q, eps, rng):
    if 0 in counts:
        return counts.index(0)
    if rng.random() < eps:
        return rng.randrange(len(q))
    return rng.choice([i for i,v in enumerate(q) if v == max(q)])"""),
    ("run", """assert choose([1,0,0],[1,0,0],0,Random(1))==1
assert {choose([1]*3,[1,1,0],0,Random(i)) for i in range(50)}=={0,1}
assert {choose([1]*3,[1,0,0],1,Random(i)) for i in range(50)}=={0,1,2}
print('통과')"""),
    ("sol", """동점 처리에도 무작위 추첨을 쓴다. 카드의 실제 클릭률은 입력에 없다."""),
    ("md", """## 8. 반복 실험

아래 trial은 (클릭 수, 후회, B 선택 횟수)를 돌려준다. 시드 0부터 n−1까지 순서대로 실행해 결과 목록을 반환한다.

<details><summary>힌트</summary>

시드별로 결과표를 고정하고 선택용 난수와 분리했다. 같은 조건에서 정책을 다시 비교할 수 있다.

</details>"""),
    ("run", """def trial(seed, eps, rounds=200):
    rates = (0.45, 0.60, 0.50)
    k = len(rates)
    env = Random(2 * seed)
    agent = Random(2 * seed + 1)
    counts = [0] * k
    q = [0.0] * k
    clicks = 0
    for t in range(rounds):
        row = [int(env.random() < p) for p in rates]
        a = choose(counts, q, eps, agent)
        r = row[a]
        clicks += r
        counts[a] += 1
        q[a] = update(q[a], counts[a], r)
    regret = loss(counts, rates)
    return clicks, regret, counts[1]
"""),
    ("todo", """def runs(eps, rounds, n):
    return ...""", """def runs(eps, rounds, n):
    return [trial(s,eps,rounds) for s in range(n)]"""),
    ("run", """result = runs(0.1,200,100)
assert len(result)==100 and result[3]==trial(3,0.1,200)
assert round(mean(x[0] for x in result),2)==111.51
assert runs(0,3,2)==[trial(i,0,3) for i in range(2)]
print('통과')"""),
    ("sol", """시드별로 결과표를 고정하고 선택용 난수와 분리했다. 같은 조건에서 정책을 다시 비교할 수 있다."""),
    ("md", """## 9. 시드별 차이

두 결과 목록은 같은 시드 순서로 정렬돼 있다. 각 시드에서 첫 정책의 후회에서 둘째 정책의 후회를 뺀 목록을 만든다. 길이가 다르면 ValueError를 낸다.

<details><summary>힌트</summary>

차이가 양수면 둘째 정책의 후회가 작다. 표준오차는 두 정책의 개별 표준편차 대신 차이 목록에서 구한다.

</details>"""),
    ("todo", """def differences(first, second):
    return ...""", """def differences(first, second):
    return [a[1]-b[1] for a,b in zip(first,second,strict=True)]"""),
    ("run", """assert differences([(8,2,1),(3,0,2)],[(4,1,2),(1,3,1)])==[1,-3]
for left, right in [(result[:-1],result),(result,result[:-1])]:
    try:
        differences(left,right)
    except ValueError:
        pass
    else:
        raise AssertionError("시드 수가 다른 결과를 비교했다")
d = differences(runs(0,200,100),result)
print(mean(d), stdev(d)/sqrt(len(d)))
print('통과')"""),
    ("sol", """차이가 양수면 둘째 정책의 후회가 작다. 표준오차는 두 정책의 개별 표준편차 대신 차이 목록에서 구한다."""),
    ("md", """## 10. 기간 바꾸기

시드 100개로 ε=0과 ε=0.1을 비교한다. 각 기간에 대해 (평균 후회 차이, 둘째 정책의 후회가 엄격히 작았던 시드 수)를 반환한다.

<details><summary>힌트</summary>

3회는 모두 강제 노출이라 같다. 나머지에서는 차이의 크기와 이긴 횟수를 함께 보자. 몇 번의 큰 개선이 평균을 바꿀 수 있다.

</details>"""),
    ("todo", """def compare(rounds):
    return ...""", """def compare(rounds):
    d = differences(runs(0,rounds,100),runs(0.1,rounds,100))
    return mean(d), sum(x>0 for x in d)"""),
    ("run", """assert compare(3)==(0,0)
assert compare(200)==(mean(d),sum(x>0 for x in d))
for t in (3,20,200,500):
    print(t,compare(t))
print('통과')"""),
    ("sol", """3회는 모두 강제 노출이라 같다. 같은 시드 0~99로 실행한 결과를 대조하자. 평균은 탐욕 정책의 후회에서 탐험 비율 10%인 정책의 후회를 뺀 값이다.

- 20회 예산에서는 평균 차이가 약 −0.002이고 탐험한 쪽이 25번 이겼다. 32번은 동점이었다.
- 200회에서는 평균 차이가 약 1.791이지만 탐험한 쪽이 이긴 횟수는 34번뿐이다. 나머지 66번의 작은 손해를 34번의 개선이 합계에서 넘어섰다.
- 500회에서는 평균 차이가 약 8.123이고 탐험한 쪽이 36번 이겼다.

평균 후회가 작다는 것과 더 자주 이긴다는 것은 서로 다른 주장이다. 특정 시드에서 탐욕 정책이 첫 성공에 갇혔는지 두 정책의 B 선택 횟수를 비교해 보자. 이 수치는 위 환경에서 얻은 예시다."""),
    ("md", """## 결과 보고

예산별로 두 정책의 평균 후회 차이와 승리 횟수를 기록한다. 가장 불리한 시드를 하나 골라 원점수를 제시한다. 이 결과를 실제 추천에 바로 적용하기 어려운 이유를 두 가지 적는다."""),
]
