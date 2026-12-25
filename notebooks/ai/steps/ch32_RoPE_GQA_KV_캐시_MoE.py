"""32장 · 위치 회전, KV 캐시와 전문가 선택."""

CELLS = [
    ("md", """# 32장 · 긴 문맥에 필요한 메모리

파이썬 표준 라이브러리만 사용한다. 모델을 내려받거나 실제 캐시를 할당하지 않는다. 먼저 4,096토큰을 8,192토큰으로 늘리면 무엇이 두 배가 되는지 적어 보자."""),
    ("run", """from math import sin, cos, pi, isclose
MiB = 2**20
GiB = 2**30"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 두 좌표 회전", "각도는 라디안이다. (x cos θ − y sin θ, x sin θ + y cos θ)를 반환한다.",
     "def rotate(v, angle):",
     """    x, y = v
    c, s = cos(angle), sin(angle)
    return x*c - y*s, x*s + y*c""",
     """x,y = rotate((1,0), pi/2)
assert isclose(x,0,abs_tol=1e-9) and isclose(y,1)
x,y = rotate((3,4), .71)
assert isclose(x*x + y*y, 25)""")

task("2. 회전 뒤 내적", "질의 q와 키 k를 각자의 위치에 주파수 w를 곱한 각도로 회전한다. 두 결과의 내적을 반환한다.",
     "def score(q, k, m, n, w):",
     """    a, b = rotate(q, m*w)
    c, d = rotate(k, n*w)
    return a*c + b*d""",
     """assert isclose(score((1,0),(1,0),3,2,pi/3), .5)
assert isclose(score((1,0),(0,1),1,0,pi/2), 1)
assert isclose(score((2,1),(1,3),5,2,.4), score((2,1),(1,3),15,12,.4))""")

task("3. 헤드 배정", "질의 헤드 번호는 0부터 센다. 연속한 질의 헤드를 같은 크기의 그룹으로 묶어 대응하는 KV 헤드 번호를 반환한다. 양의 정수 개수만 입력한다. 균등 분할이 불가능하면 ValueError를 낸다.",
     "def kv_index(i, hq, hkv):",
     """    if hq % hkv or not 0 <= i < hq:
        raise ValueError("헤드 구성")
    return i // (hq // hkv)""",
     """assert [kv_index(i,8,2) for i in range(8)] == [0,0,0,0,1,1,1,1]
assert kv_index(31,32,8) == 7 and kv_index(3,4,1) == 0
try:
    kv_index(0,8,3)
except ValueError:
    pass
else:
    raise AssertionError("균등 분할 확인")""")

task("4. 캐시 바이트 수", "모든 층과 요청이 같은 길이를 쓴다. 키와 값을 모두 센다. width는 헤드 하나의 차원이다.",
     "def cache_bytes(batch, layers, tokens, hkv, width, size):",
     "    return 2 * batch * layers * tokens * hkv * width * size",
     """assert cache_bytes(1,1,3,2,4,2) == 96
assert cache_bytes(1,32,4096,8,128,2) == 512*MiB
assert cache_bytes(2,32,4096,32,128,2) == 4*GiB""")

task("5. 길이별 비교표", "32층, 헤드당 128차원, 원소당 2바이트, 요청 1개다. KV 헤드가 32, 8, 1인 순서로 MiB 목록을 반환한다.",
     "def compare(tokens):",
     "    return [cache_bytes(1,32,tokens,h,128,2) / MiB for h in (32,8,1)]",
     """assert compare(1) == [.5,.125,.015625]
assert compare(4096) == [2048,512,64]
assert compare(8192) == [4096,1024,128]
for length in (2048,4096,8192):
    print(length, compare(length))""")

task("6. 요청당 토큰 한도", "32층, KV 헤드 8개, 128차원, 2바이트다. 캐시 전용 예산을 동시 요청에 똑같이 나눈다. 남는 바이트는 버린다.",
     "def capacity(budget_bytes, batch):",
     "    return budget_bytes // cache_bytes(batch,32,1,8,128,2)",
     """assert capacity(GiB,2) == 4096
assert capacity(GiB-1,2) == 4095
assert capacity(1,1) == 0""")

task("7. 길이가 다른 요청", "6번의 모델을 쓴다. 요청별 실제 길이 합으로 센 바이트 수와 모두 최장 길이로 맞췄을 때의 바이트 수를 순서대로 반환한다. 길이 목록은 비어 있지 않다.",
     "def layouts(lengths):",
     """    unit = cache_bytes(1,32,1,8,128,2)
    return sum(lengths)*unit, len(lengths)*max(lengths)*unit""",
     """assert layouts([3,1,2]) == (6*131072,9*131072)
assert layouts([1024,4096]) == (640*MiB,1024*MiB)
assert layouts([10,10])[0] == layouts([10,10])[1]""")

task("8. 전문가 선택", "점수가 큰 전문가 k명의 번호를 리스트로 반환한다. 동점이면 번호가 작은 쪽을 먼저 고른다. k는 1 이상 전문가 수 이하다.",
     "def top_experts(scores, k):",
     "    return sorted(range(len(scores)), key=lambda i: (-scores[i],i))[:k]",
     """assert top_experts([.2,.3,.2,.3],3) == [1,3,0]
assert top_experts([.1,.5,.3,.1],2) == [1,2]
assert top_experts([.4,.4,.2],1) == [0]""")

task("9. 선택한 출력 합치기", "점수는 양수이고 합이 1인 확률이다. 선택한 항목의 확률을 다시 합이 1이 되게 나눠 스칼라 출력의 가중합을 구한다.",
     "def mix(probs, outputs, k):",
     """    ids = top_experts(probs,k)
    mass = sum(probs[i] for i in ids)
    return sum(probs[i]*outputs[i] for i in ids) / mass""",
     """assert isclose(mix([.2,.3,.5],[10,4,0],2),1.5)
assert isclose(mix([.1,.5,.3,.1],[99,2,6,99],2),3.5)
assert isclose(mix([.6,.4],[3,7],1),3)""")

task("10. 토큰별 배정 수", "토큰마다 전문가 k명을 고르고 각 전문가가 몇 번 선택됐는지 센다. 점수표는 비어 있지 않고 각 행의 길이는 같다.",
     "def loads(matrix, k):",
     """    counts = [0]*len(matrix[0])
    for row in matrix:
        for i in top_experts(row,k):
            counts[i] += 1
    return counts""",
     """matrix = [[.1,.5,.3,.1],[.4,.3,.2,.1],[.1,.6,.1,.2]]
assert loads(matrix,2) == [1,3,1,1]
assert sum(loads(matrix,2)) == 6
assert loads(matrix,1) == [1,2,0,0]
print(loads(matrix,2))""")

CELLS.append(("md", """## 마지막 예측

4096토큰, KV 헤드 8개에서 길이를 두 배로 늘리고 KV 헤드를 절반으로 줄인다. 캐시는 어떻게 바뀔까? 전문가 선택 수도 두 명에서 한 명으로 줄이면 캐시가 더 줄까?

<details><summary>해설</summary>

길이와 KV 헤드 수의 곱은 같으므로 요청 하나당 512 MiB다. 전문가 선택 수는 이 캐시 식에 들어가지 않는다. 캐시가 같아도 질의가 읽을 토큰 수와 전문가 연산량은 달라질 수 있다.
</details>"""))
