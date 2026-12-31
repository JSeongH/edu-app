CELLS = [
    ("md", """# 14장 실습 · 블록 할당과 저널 복구 모형

14장의 블록 계산, 비트맵 할당, 아이노드 포인터, 경로 찾기, 저널 복구를 모형으로 만든다. 실제 파일은 만들지 않는다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다."""),
    ("run", """import math

BLOCK = 4096
print("준비 완료")"""),
    ("md", """## 1. 블록 몇 개가 필요한가

`blocks_needed(size, block=BLOCK)`는 `size`바이트 파일이 받는 블록 수를 돌려준다. 0바이트면 0이다.

<details><summary>힌트</summary>

나눗셈을 올림한다. `math.ceil`이나 `-(-size // block)`을 쓴다.

</details>"""),
    ("todo", """def blocks_needed(size, block=BLOCK):
    ...""", """def blocks_needed(size, block=BLOCK):
    return math.ceil(size / block)"""),
    ("run", """assert [blocks_needed(s) for s in (0, 1, 4096, 4097, 10000)] == [0, 1, 1, 2, 3]
assert blocks_needed(8193) == 3 and blocks_needed(100, 64) == 2
print("통과")"""),
    ("sol", """1바이트도 블록 하나를 받는다. 작은 파일이 아주 많으면 실제 내용보다 훨씬 많은 공간을 쓴다."""),
    ("md", """## 2. 최대 파일 크기

`max_size(direct, block=BLOCK, ptr=4, double=False)`는 직접 포인터 `direct`개와 간접 포인터 1개(그리고 `double`이 참이면 이중 간접 포인터 1개)로 만들 수 있는 가장 큰 파일의 바이트 수를 돌려준다. 블록 번호 하나는 `ptr`바이트다.

<details><summary>힌트</summary>

간접 블록 하나의 포인터 수는 `block // ptr`이다. 이중 간접은 그 제곱만큼 데이터 블록을 더 가리킨다.

</details>"""),
    ("todo", """def max_size(direct, block=BLOCK, ptr=4, double=False):
    ...""", """def max_size(direct, block=BLOCK, ptr=4, double=False):
    n = block // ptr
    blocks = direct + n + (n * n if double else 0)
    return blocks * block"""),
    ("run", """assert max_size(12) // 1024 == 4144
assert max_size(10) // 1024 == 4136
assert max_size(12, double=True) // 2**20 == 4100
assert max_size(12, block=8192) == (12 + 2048) * 8192
print("통과")"""),
    ("sol", """간접 포인터 하나가 데이터 블록 1024개를 늘린다. 이중 간접은 1024×1024개를 늘려 약 4GiB까지 간다."""),
    ("md", """## 3. 비트맵 할당기

`Bitmap(n)`의 `alloc(count)`는 앞에서부터 빈 블록 `count`개를 찾아 1로 바꾸고 번호 리스트를 돌려준다. 모자라면 아무것도 바꾸지 않고 `OSError`를 낸다. `free(blocks)`는 그 블록을 0으로 되돌리고, `show()`는 비트를 문자열로 돌려준다.

<details><summary>힌트</summary>

먼저 빈 번호를 모아 개수를 확인한 다음에 바꾼다. 그래야 모자랄 때 비트맵이 반쯤 바뀌지 않는다.

</details>"""),
    ("todo", """class Bitmap:
    def __init__(self, n):
        ...

    def alloc(self, count):
        ...

    def free(self, blocks):
        ...

    def show(self):
        ...""", """class Bitmap:
    def __init__(self, n):
        self.bits = [0] * n

    def alloc(self, count):
        got = [i for i, b in enumerate(self.bits) if b == 0][:count]
        if len(got) < count:
            raise OSError("빈 블록이 모자란다")
        for i in got:
            self.bits[i] = 1
        return got

    def free(self, blocks):
        for i in blocks:
            self.bits[i] = 0

    def show(self):
        return "".join(map(str, self.bits))"""),
    ("run", """bm = Bitmap(16)
a, b, c = bm.alloc(3), bm.alloc(2), bm.alloc(3)
assert (a, b, c) == ([0, 1, 2], [3, 4], [5, 6, 7])
bm.free(b)
assert bm.alloc(3) == [3, 4, 8] and bm.show() == "1111111110000000"
small = Bitmap(4)
small.alloc(3)
try:
    small.alloc(2)
except OSError:
    pass
else:
    raise AssertionError("모자라면 OSError를 내야 한다")
assert small.show() == "1110"
print("통과")"""),
    ("sol", """지운 파일의 자리를 먼저 채우므로 새 파일의 블록이 흩어진다. 단편화다. 모자랄 때 바꾸지 않는 것은 14-7절의 일관성과 같은 생각이다."""),
    ("md", """## 4. 파일 안의 위치 찾기

`locate(pos, direct=12, ptrs=1024, block=BLOCK)`는 파일 안의 바이트 위치 `pos`가 어느 포인터에 있는지를 `("직접", i)`, `("간접", i)`, `("이중 간접", (i, j))` 중 하나로 돌려준다.

<details><summary>힌트</summary>

`k = pos // block`에서 시작한다. `direct`를 빼고, 그다음 `ptrs`를 빼면서 범위를 확인한다. 이중 간접은 `divmod(k, ptrs)`다.

</details>"""),
    ("todo", """def locate(pos, direct=12, ptrs=1024, block=BLOCK):
    ...""", """def locate(pos, direct=12, ptrs=1024, block=BLOCK):
    k = pos // block
    if k < direct:
        return ("직접", k)
    k -= direct
    if k < ptrs:
        return ("간접", k)
    return ("이중 간접", divmod(k - ptrs, ptrs))"""),
    ("run", """assert locate(0) == ("직접", 0) and locate(4096 * 11) == ("직접", 11)
assert locate(4096 * 12) == ("간접", 0) and locate(50000) == ("간접", 0)
assert locate(4096 * 1036) == ("이중 간접", (0, 0))
assert locate(4096 * 2060) == ("이중 간접", (1, 0))
assert locate(100, direct=2, ptrs=4, block=10) == ("이중 간접", (1, 0))
print("통과")"""),
    ("sol", """13장의 주소 나누기와 같다. 위치를 블록 번호로 바꾸고, 블록 번호를 포인터 표에서 찾는다."""),
    ("md", """## 5. 경로 찾기

`resolve(path, inodes, root=2)`는 아이노드 표 `inodes`로 경로의 아이노드 번호를 돌려준다. 디렉터리는 `{"type": "dir", "entries": {...}}`, 파일은 `{"type": "file"}`이다. 이름이 없거나 중간이 디렉터리가 아니면 `FileNotFoundError`를 낸다. `"/"`는 루트 번호다.

<details><summary>힌트</summary>

`path.strip("/")`가 빈 문자열이면 루트를 돌려준다. 이름마다 지금 아이노드가 디렉터리인지, 그 이름이 `entries`에 있는지 확인한다.

</details>"""),
    ("run", """FS = {
    2: {"type": "dir", "entries": {"foo": 12, "etc": 7}},
    12: {"type": "dir", "entries": {"bar": 31}},
    7: {"type": "dir", "entries": {}},
    31: {"type": "file"},
}"""),
    ("todo", """def resolve(path, inodes, root=2):
    ...""", """def resolve(path, inodes, root=2):
    num = root
    parts = path.strip("/")
    if not parts:
        return num
    for name in parts.split("/"):
        node = inodes[num]
        if node["type"] != "dir" or name not in node["entries"]:
            raise FileNotFoundError(path)
        num = node["entries"][name]
    return num"""),
    ("run", """assert resolve("/foo/bar", FS) == 31
assert resolve("/", FS) == 2 and resolve("/etc", FS) == 7
for bad in ["/etc/bar", "/foo/bar/baz", "/nope"]:
    try:
        resolve(bad, FS)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError(bad)
print("통과")"""),
    ("sol", """`/foo/bar/baz`는 `bar`가 파일이라 더 들어갈 수 없다. 이름은 디렉터리에만 있으므로 파일 아이노드에서는 다음 이름을 찾을 곳이 없다."""),
    ("md", """## 6. 저널 복구

저널 `log`는 항목 리스트다. `("TxB", t)`는 트랜잭션 `t`의 시작, `("W", t, 블록)`은 그 트랜잭션이 바꿀 블록, `("TxE", t)`는 끝이다. `replay(log)`는 TxE까지 있는 트랜잭션의 블록만 저널에 나온 순서대로 리스트로 돌려준다. TxE가 없는 트랜잭션은 버린다.

<details><summary>힌트</summary>

먼저 한 번 훑어 TxE가 있는 트랜잭션 번호의 집합을 만든다. 다시 훑으면서 그 집합에 속한 `"W"` 항목의 블록만 모은다.

</details>"""),
    ("todo", """def replay(log):
    ...""", """def replay(log):
    done = {e[1] for e in log if e[0] == "TxE"}
    return [e[2] for e in log if e[0] == "W" and e[1] in done]"""),
    ("run", """log = [("TxB", 1), ("W", 1, "데이터 9"), ("W", 1, "비트맵"), ("W", 1, "아이노드 12"), ("TxE", 1),
       ("TxB", 2), ("W", 2, "데이터 10"), ("W", 2, "비트맵")]
assert replay(log) == ["데이터 9", "비트맵", "아이노드 12"]
assert replay(log[:4]) == []
assert replay(log + [("W", 2, "아이노드 12"), ("TxE", 2)])[-3:] == ["데이터 10", "비트맵", "아이노드 12"]
print("통과")"""),
    ("sol", """트랜잭션 2는 TxE 전에 끊겼으므로 버린다. 그래서 복구 뒤의 디스크는 트랜잭션 1까지 끝난 상태이고, 트랜잭션 2는 아예 없었던 것이 된다."""),
]
