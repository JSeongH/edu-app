"""33장 · 작은 바이그램 언어 모델의 중복 실험."""

CELLS = [
    ("md", """# 33장 · 시험지를 먼저 본 언어 모델

파이썬 표준 라이브러리만 쓴다. 가상의 역에서 보낸 세 토큰 방송 기록을 직접 만든다. 평가용 묶음 E와 추가 확인용 묶음 H를 구별한다. 40회와 160회의 결과를 모두 보고하고 H로 설정을 고르지 않는다."""),
    ("run", """from collections import Counter
from math import exp, log, isclose
stations = ["가람", "나루", "다솜", "라온"]
colors = ["빨강", "노랑", "초록", "파랑"]
actions = ["정지", "대기", "출발", "환승"]

def block(shift):
    result = []
    for i, station in enumerate(stations):
        j = (i + shift) % 4
        result.append(" ".join([station, colors[j], actions[j]]))
    return result

base, other, E, H = [block(i) for i in range(4)]
clean = base + other
mixed = base + ["  " + doc.replace(" ", "  ") for doc in E]
print(clean, mixed, E, H, sep="\\n")"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 공백 정리", "앞뒤 공백을 없애고 단어 사이의 공백과 탭을 공백 한 칸으로 통일한다.",
     "def normalize(doc):",
     '    return " ".join(doc.split())',
     """assert normalize("  가람   초록\\t출발 ") == E[0]
assert normalize("   ") == ''""")

task("2. 겹치는 문서 찾기", "정리한 빈 문서는 제외한다. 두 묶음의 공통 문서를 중복 없는 집합으로 반환한다.",
     "def overlap(left, right):",
     """    a = {normalize(d) for d in left}
    b = {normalize(d) for d in right}
    return (a & b) - {""}""",
     """assert not (set(mixed) & set(E))
assert overlap(mixed,E) == set(E)
assert not overlap(clean,E) and not overlap(mixed,H)
assert overlap(["a b"," a  b ","c"],["a b","d"]) == {"a b"}
assert not overlap([" "],["  "])""")

task("3. 어휘 만들기", "훈련 문서에서 정리한 단어를 모아 유니코드 순으로 정렬하고 0부터 번호를 붙인 사전을 만든다.",
     "def vocab(docs):",
     """    words = {w for d in docs for w in normalize(d).split()}
    return {w:i for i,w in enumerate(sorted(words))}""",
     """V = vocab(clean)
assert len(V) == 12 and V == vocab(mixed)
assert vocab(["나 가 가"]) == {"가":0, "나":1}
assert Counter(" ".join(clean).split()) == Counter(" ".join(mixed).split())""")

task("4. 문서 안에서 예측 쌍 만들기", "각 문서를 토큰 ID 목록으로 바꾼다. 문서별로 이웃한 두 ID를 (입력, 정답)으로 묶고 한 목록에 모은다. 모르는 단어는 KeyError로 표시한다.",
     "def pairs(docs, ids):",
     """    result = []
    for doc in docs:
        seq = [ids[w] for w in normalize(doc).split()]
        result.extend(zip(seq, seq[1:]))
    return result""",
     """train = pairs(clean,V)
assert pairs(["", "a", "a b a b"], {"a":0,"b":1}) == [(0,1),(1,0),(0,1)]
assert len(train) == len(pairs(mixed,V)) == 16
assert pairs(["가람 빨강","노랑 대기"], V) == [(V["가람"],V["빨강"]),(V["노랑"],V["대기"])]
assert len(pairs(E,V)) == len(pairs(H,V)) == 8
try:
    pairs(["가람 보라"],V)
except KeyError:
    pass
else:
    raise AssertionError("미등록 단어를 확인하세요")""")

task("5. 확률로 바꾸기", "한 행에서 최댓값을 빼고 지수 함수를 적용한다. 합이 1이 되도록 나눈다.",
     "def softmax(row):",
     """    high = max(row)
    values = [exp(v-high) for v in row]
    total = sum(values)
    return [v/total for v in values]""",
     """assert softmax([1000,1000]) == [.5,.5]
assert isclose(softmax([0,log(3)])[1],.75)""")

task("6. 평균 손실", "각 (x,y)에서 W[x]에 소프트맥스를 적용하고 정답 y의 음의 자연로그를 평균한다. 이 실험의 표와 비어 있지 않은 쌍 목록을 가정한다.",
     "def loss(W, data):",
     "    return -sum(log(softmax(W[x])[y]) for x,y in data) / len(data)",
     """zero = [[0.0]*len(V) for _ in V]
assert isclose(loss([[0,log(3)],[0,0]],[(0,0),(1,1)]), (log(4)+log(2))/2)
assert isclose(loss(zero,train),log(12))
assert isclose(loss([[0,log(3)],[0,0]],[(0,1)]),-log(.75))""")

task("7. 전체 묶음 기울기", "원래 표 W를 유지한다. 각 쌍에 대해 입력 행의 모든 열에 (예측 확률 − 정답 표시)를 더하고 전체 쌍 수로 나눈다.",
     "def gradient(W, data):",
     """    grad = [[0.0]*len(row) for row in W]
    for x,y in data:
        for j,p in enumerate(softmax(W[x])):
            grad[x][j] += (p - int(j == y)) / len(data)
    return grad""",
     """g = gradient(zero,train)
assert isclose(g[V["가람"]][V["빨강"]],-5/96)
assert isclose(g[V["가람"]][V["초록"]],1/96)
assert all(isclose(v,w) for row,ref in zip(gradient([[0,log(3)],[0,0]],[(0,0),(0,1)]),[[-.25,.25],[0,0]]) for v,w in zip(row,ref))
assert all(abs(sum(row)) < 1e-12 for row in g)
assert all(v == 0 for row in zero for v in row)""")

task("8. 처음부터 학습하기", "크기 n×n의 영행렬로 시작한다. 매회 전체 기울기를 구한 뒤 각 원소에서 학습률을 곱한 기울기를 뺀다.",
     "def fit(data, n, steps, lr=1.0):",
     """    W = [[0.0]*n for _ in range(n)]
    for _ in range(steps):
        g = gradient(W,data)
        W = [[v-lr*d for v,d in zip(row,grad)] for row,grad in zip(W,g)]
    return W""",
     """assert fit(train,len(V),0) == zero
one = fit(train,len(V),1)
assert isclose(one[V["가람"]][V["빨강"]],5/96)
assert loss(one,train) < loss(zero,train)
assert fit(train,len(V),3,0) == zero""")

task("9. 훈련과 평가 분리", "훈련 문서로만 어휘와 모델을 만든다. 훈련, E, H의 평균 손실을 순서대로 튜플로 반환한다.",
     "def experiment(docs, steps):",
     """    ids = vocab(docs)
    data = pairs(docs,ids)
    W = fit(data,len(ids),steps)
    return loss(W,data), loss(W,pairs(E,ids)), loss(W,pairs(H,ids))""",
     """for steps in (0,40,160):
    for name, docs in [("분리",clean),("혼입",mixed)]:
        print(steps,name,[round(v,4) for v in experiment(docs,steps)])
for steps in (40,160):
    a,b = experiment(clean,steps),experiment(mixed,steps)
    assert isclose(a[0],b[0]) and isclose(a[2],b[2])
    assert b[1] < a[1] and isclose(b[1],b[0])""")

task("10. 예측 위치별로 원인 분리", "문서마다 정확히 세 토큰이다. E의 쌍을 짝수 인덱스와 홀수 인덱스로 나눠 역→색 손실과 색→행동 손실을 반환한다.",
     "def by_position(W, data):",
     "    return loss(W,data[::2]), loss(W,data[1::2])",
     """for docs in (clean,mixed):
    W = fit(pairs(docs,V),len(V),160)
    a,b = by_position(W,pairs(E,V))
    print(round(a,4),round(b,4))
    assert isclose((a+b)/2,loss(W,pairs(E,V)))
    assert isclose(b,.05756,abs_tol=.00001)
    assert isclose(a,4.55655 if docs is clean else .80406,abs_tol=.00001)""")

CELLS.append(("md", """## 결론 쓰기

혼입 조건의 E 점수가 더 좋다. 다른 역 방송도 더 잘 맞힐 것이라고 결론 내릴 수 있을까? H에서 확인한 수치와 위치별 손실을 근거로 두 문장을 써 보자.

<details><summary>해설</summary>

두 조건은 H에서 같은 손실을 냈다. E에서 차이를 만든 것은 학습 중 본 역과 색의 조합이다. 색에서 행동으로 가는 규칙은 두 조건 모두 익혔다. 실제 문서에서 같은 크기의 차이가 난다고 일반화할 수 없다.
</details>"""))
