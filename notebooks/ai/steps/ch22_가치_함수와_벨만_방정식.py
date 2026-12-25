"""22장 실습. 표준 라이브러리만 사용한다."""

CELLS = [
    ("md", """# 22장 · 두 가지 계획 방법으로 배송 경로 찾기

표에서 B의 성공 확률만 p로 바꾼다. 행동마다 결과를 (확률, 직후 보상, 다음 상태) 목록으로 쓴다.
None은 종료다. 기본 할인율은 0.8이다. 먼저 S, A, B의 가치를 손으로 적고 함수의 빈칸을 순서대로 채운다.
마지막에는 커널을 재시작하고 전체 실행한다. 권장 시간은 2시간이다."""),
    ("run", """from math import isclose

def model(p=1):
    return {
        "S":{"가까이":[(1,4,None)],"출발":[(1,0,"A")]},
        "A":{"중간":[(1,3,None)],"계속":[(1,0,"B")]},
        "B":{"최종":[(p,8,None),(1-p,0,None)]}
    }

initial = {"S":"가까이","A":"중간","B":"최종"}
final = {"S":"출발","A":"계속","B":"최종"}

def grid(top):
    return {
        "S":{"→":[(1,0,"X")],"↓":[(1,0,"Y")]},
        "X":{"→":[(1,top,None)],"↓":[(1,0,"Z")]},
        "Y":{"→":[(1,0,"Z")]},
        "Z":{"→":[(1,8,None)]}
    }"""),
    ("md", """## 1. 한 결과의 가치

종료 후에는 next_v에 무엇이 들어 있어도 추가 보상을 더하지 않는다.

<details><summary>힌트</summary>

done이 참일 때 바로 r을 돌려준다.

</details>"""),
    ("todo", """def target(r, next_v, done, gamma):
    return ...""", """def target(r, next_v, done, gamma):
    return r if done else r + gamma * next_v"""),
    ("run", """assert target(8,8,True,0.8)==8 and target(1,4,False,0.5)==3
print("통과")"""),
    ("sol", """종료 때 받은 보상은 r에 이미 포함되었다."""),
    ("md", """## 2. 환경이 만드는 평균

결과 목록 (확률, 보상, 다음 상태)에서 행동 가치를 계산한다. 다음 상태 None은 종료다.

<details><summary>힌트</summary>

종료 상태에는 v의 값이 없으므로 get을 사용한다.

</details>"""),
    ("todo", """def qvalue(outcomes, v, gamma):
    return ...""", """def qvalue(outcomes, v, gamma):
    return sum(p * target(r, v.get(s, 0), s is None, gamma) for p,r,s in outcomes)"""),
    ("run", """assert qvalue([(.25,-2,None),(.75,2,"A")],{"A":4},.5)==2.5
assert qvalue(model(0.75)["B"]["최종"],{},0.8)==6
assert qvalue([(0.5,2,None),(0.5,1,"A")],{"A":4},0.5)==2.5
print("통과")"""),
    ("sol", """각 결과의 보상과 미래 가치를 더한 뒤 확률을 곱한다."""),
    ("md", """## 3. 정책이 만드는 평균

행동별 확률 딕셔너리와 행동별 Q 딕셔너리로 상태 가치를 구한다.

<details><summary>힌트</summary>

행동 이름으로 두 표를 연결한다.

</details>"""),
    ("todo", """def mix(prob, q):
    return ...""", """def mix(prob, q):
    return sum(p*q[a] for a,p in prob.items())"""),
    ("run", """assert isclose(mix({"중간":0.5,"계속":0.5},{"계속":4.8,"중간":3}),3.9)
assert mix({"x":0.75,"y":0.25},{"x":4,"y":8})==5
print("통과")"""),
    ("sol", """딕셔너리 순서가 달라도 행동 이름으로 대응시킨다."""),
    ("md", """## 4. 고정 정책 평가

이 배송 지도는 순환이 없다. B, A, S 순으로 policy가 지정한 행동의 가치를 저장해 딕셔너리로 돌려준다.

<details><summary>힌트</summary>

아직 계산하지 않은 상태의 값은 읽지 않는다.

</details>"""),
    ("todo", """def evaluate(env, policy, gamma):
    return ...""", """def evaluate(env, policy, gamma):
    v = {}
    for s in ("B","A","S"):
        v[s] = qvalue(env[s][policy[s]], v, gamma)
    return v"""),
    ("run", """assert evaluate(model(), initial, 0.8)=={"S":4,"A":3,"B":8}
assert isclose(evaluate(model(0.75), final, 0.8)["S"],3.84)
print("통과")"""),
    ("sol", """다음 상태의 값을 먼저 계산하면 이 지도에서는 한 번의 역순 순회로 정확히 평가할 수 있다."""),
    ("md", """## 5. 정책 개선

기존 정책을 복사한다. 모든 상태에서 같은 v를 이용하고 엄격히 좋은 행동만 교체한다. 입력은 바꾸지 않는다.

<details><summary>힌트</summary>

max(scores, key=scores.get)으로 후보를 구한다.

</details>"""),
    ("todo", """def improve(env, policy, v, gamma):
    return ...""", """def improve(env, policy, v, gamma):
    new = policy.copy()
    for s, actions in env.items():
        scores = {a:qvalue(out,v,gamma) for a,out in actions.items()}
        best = max(scores, key=scores.get)
        if scores[best] > scores[policy[s]]:
            new[s] = best
    return new"""),
    ("run", """p = initial.copy()
assert improve(model(),initial,{"S":4,"A":5,"B":8},.8)["S"]=="가까이"
assert improve(model(),p,evaluate(model(),p,0.8),0.8)==dict(initial,A="계속")
assert p==initial
assert improve(model(),final,{"B":8,"A":5,"S":4},0.8)["S"]=="출발"
print("통과")"""),
    ("sol", """처음에는 A만 바뀐다. 마지막 검사는 S의 두 값이 4로 같아서 기존 출발 행동을 유지한다."""),
    ("md", """## 6. 정책 반복

초기 정책부터 안정된 정책까지 중복 없이 목록으로 반환한다. 최대 10회 뒤에도 안정되지 않으면 예외를 낸다.

<details><summary>힌트</summary>

평가한 뒤 개선하고 이전 정책과 비교한다.

</details>"""),
    ("todo", """def policies(env, first, gamma):
    return ...""", """def policies(env, first, gamma):
    history = [first.copy()]
    for _ in range(10):
        old = history[-1]
        new = improve(env,old,evaluate(env,old,gamma),gamma)
        if new == old:
            return history
        history.append(new)
    raise RuntimeError("정책이 안정되지 않음")"""),
    ("run", """assert policies(model(),initial,0.8)==[initial,dict(initial,A="계속"),final]
assert policies(model(),final,0.8)==[final]
print("통과")"""),
    ("sol", """모든 상태의 행동이 같아졌을 때만 멈춘다. 방문하지 않던 A의 개선도 기록한다."""),
    ("md", """## 7. 가치 반복 한 회

이전 표만 읽어 각 상태의 최대 행동 가치를 새 딕셔너리로 반환한다.

<details><summary>힌트</summary>

행동별 qvalue 중 가장 큰 값을 저장한다.

</details>"""),
    ("todo", """def sweep(env, old, gamma):
    return ...""", """def sweep(env, old, gamma):
    return {s:max(qvalue(out,old,gamma) for out in actions.values())
            for s,actions in env.items()}"""),
    ("run", """v0 = dict.fromkeys("SAB",0)
v1 = sweep(model(),v0,0.8)
assert v1=={"S":4,"A":3,"B":8} and sum(v0.values())==0
v2 = sweep(model(),v1,0.8)
assert v2["S"]==4 and isclose(v2["A"],6.4)
assert isclose(sweep(model(),v2,0.8)["S"],5.12)
print("통과")"""),
    ("sol", """B의 8은 두 번째 갱신에서 A로, 세 번째에서 S로 전해진다."""),
    ("md", """## 8. 순환과 멈춤

0에서 시작해 sweep을 반복한다. 최대 변화량이 tol 이하이면 (새 표, 회차)를 돌려준다. limit 안에 끝나지 않으면 None을 반환한다.

<details><summary>힌트</summary>

차이를 계산하기 전에 이전 표를 덮어쓰지 않는다.

</details>"""),
    ("todo", """def solve(env, gamma, tol=1e-9, limit=500):
    return ...""", """def solve(env, gamma, tol=1e-9, limit=500):
    v = dict.fromkeys(env,0)
    for step in range(1,limit+1):
        new = sweep(env,v,gamma)
        if max(abs(new[s]-v[s]) for s in v) <= tol:
            return new, step
        v = new
    return None"""),
    ("run", """loop = {"X":{"대기":[(1,1,"X")]}}
assert solve(loop,.5,tol=.25,limit=3)==({"X":1.75},3)
assert solve(loop,1,limit=10) is None
value, steps = solve(loop,0.8)
assert abs(value["X"]-5)<1e-8 and steps>4
assert solve(model(),0.8)[1]==4
print("통과")"""),
    ("sol", """순환에서는 한 번의 역순 계산으로 끝나지 않는다. 할인율 1에서 무한히 점수를 받는 예는 한도 초과로 표시한다."""),
    ("md", """## 9. 격자의 화살표

grid(top)의 최적 가치를 solve로 구하고 출발점에서 최적인 모든 행동을 집합으로 반환한다. 동점 비교에는 isclose를 쓴다.

<details><summary>힌트</summary>

출발점 가치와 같은 Q를 모두 찾는다.

</details>"""),
    ("todo", """def arrows(top):
    return ...""", """def arrows(top):
    env = grid(top)
    v, _ = solve(env,0.8)
    return {a for a,out in env["S"].items() if isclose(qvalue(out,v,0.8),v["S"])}"""),
    ("run", """assert arrows(4)=={"→","↓"}
assert arrows(6)=={"→","↓"}
assert arrows(7)=={"→"}
print("통과")"""),
    ("sol", """위쪽 보상이 7이면 X에서 7을 고른다. 오른쪽 경로는 5.6으로 아래쪽 5.12를 앞선다."""),
    ("md", """## 10. 두 방법 교차 검산

성공률 p에서 정책 반복의 마지막 정책과 가치 반복 결과를 구한다. 각 상태의 값이 일치하는지 확인하고 (S의 행동, A의 행동, 출발점 가치)를 반환한다.

<details><summary>힌트</summary>

같은 환경과 할인율을 두 방법에 전달한다.

</details>"""),
    ("todo", """def compare(p):
    return ...""", """def compare(p):
    env = model(p)
    policy = policies(env,initial,0.8)[-1]
    v = evaluate(env,policy,0.8)
    other, _ = solve(env,0.8)
    assert all(isclose(v[s],other[s]) for s in v)
    return policy["S"], policy["A"], v["S"]"""),
    ("run", """assert compare(0.25)==("가까이","중간",4)
assert compare(0.75)==("가까이","계속",4)
assert compare(1)[:2]==("출발","계속") and isclose(compare(1)[2],5.12)
for p in (0.25,0.75,1):
    print(p,compare(p))
print("통과")"""),
    ("sol", """성공률 0.75이면 A에서 계속의 가치는 4.8이므로 3보다 크다. 그러나 출발점으로 한 번 더 할인하면 3.84여서 가까이가 유리하다."""),
    ("md", """## 마지막 설명

A에서 계속을 고르는 것이 최적이면서도 S에서 출발을 고르지 않는 경우를 찾자. 두 행동의 비교 기준을 숫자로 쓰고, 실제 이동 기록만 있을 때 표의 어떤 항목이 사라지는지 적는다."""),
]
