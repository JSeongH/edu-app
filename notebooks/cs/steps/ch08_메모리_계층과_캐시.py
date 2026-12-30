CELLS = [
    ("md", """# 8장 실습 · 캐시 시뮬레이터

8장의 `DirectMappedCache`와 `SetAssocCache`를 준비 셀에서 다시 만든다. 빈칸 `...`을 채우고 바로 아래 점검 셀을 실행한다. Python 3.12 표준 라이브러리만 쓴다. 시간 측정은 하지 않는다. 결론은 모두 시뮬레이션의 고정된 결과로 낸다."""),
    ("run", """class DirectMappedCache:
    def __init__(self, sets=64, line=64):
        self.sets, self.line = sets, line
        self.tags = [None] * sets
        self.hits = self.misses = 0

    def access(self, addr):
        block = addr // self.line
        index, tag = block % self.sets, block // self.sets
        if self.tags[index] == tag:
            self.hits += 1
            return True
        self.tags[index] = tag           # 메모리에서 가져와 덮어쓴다
        self.misses += 1
        return False

    def rate(self):
        return self.hits / (self.hits + self.misses)


class SetAssocCache:
    def __init__(self, sets, ways, line=64):
        self.sets, self.ways, self.line = sets, ways, line
        self.data = [[] for _ in range(sets)]    # 앞이 가장 오래 쓰지 않은 줄
        self.hits = self.misses = 0

    def access(self, addr):
        block = addr // self.line
        ways = self.data[block % self.sets]
        tag = block // self.sets
        if tag in ways:
            ways.remove(tag)
            ways.append(tag)                     # 방금 썼다
            self.hits += 1
            return True
        if len(ways) == self.ways:
            ways.pop(0)                          # LRU 줄을 내보낸다
        ways.append(tag)
        self.misses += 1
        return False

    def rate(self):
        return self.hits / (self.hits + self.misses)


c = SetAssocCache(64, 12)
for a in range(0, 4096, 4):
    c.access(a)
print('준비 완료:', c.hits, c.misses)"""),
    ("md", """## 1. 주소 나누기

줄 크기 `line`과 집합 수 `sets`(둘 다 2의 거듭제곱)로 주소를 `(태그, 인덱스, 오프셋)`으로 나누는 `split(addr, line, sets)`를 쓴다.

<details><summary>힌트</summary>

오프셋 비트 수는 `line.bit_length() - 1`이다. 마스크는 `line - 1`, `sets - 1`.

</details>"""),
    ("todo", """def split(addr, line=64, sets=64):
    return ...""", """def split(addr, line=64, sets=64):
    ob = line.bit_length() - 1
    ib = sets.bit_length() - 1
    return addr >> (ob + ib), (addr >> ob) & (sets - 1), addr & (line - 1)"""),
    ("run", """assert split(0x12345) == (18, 13, 5)
assert split(0x1234, 32, 128) == (1, 17, 20)
assert split(4096) == (1, 0, 0) and split(4095) == (0, 63, 63)
assert split(0xABCDE, 16, 1) == (0xABCD, 0, 0xE)
print('통과')"""),
    ("sol", """집합이 하나뿐이면(`sets=1`) 인덱스 비트가 0개라 모든 줄이 한 집합을 쓴다. 이런 캐시를 완전 연관 캐시라고 부르기도 한다. 이 경우 오프셋 위의 비트는 모두 태그다."""),
    ("md", """## 2. 직접 사상 캐시의 적중·실패 기록

주소 목록을 직접 사상 캐시에 차례로 넣고 접근마다 `"H"`(적중) 또는 `"M"`(실패)을 담은 문자열을 돌려주는 `hm_trace(addrs, sets, line)`를 쓴다. 준비 셀의 클래스를 쓰지 말고 태그 리스트로 직접 쓴다.

<details><summary>힌트</summary>

`block = addr // line`, `index = block % sets`, `tag = block // sets`. 실패하면 그 자리의 태그를 바꾼다.

</details>"""),
    ("todo", """def hm_trace(addrs, sets=4, line=16):
    return ...""", """def hm_trace(addrs, sets=4, line=16):
    tags = [None] * sets
    out = []
    for addr in addrs:
        block = addr // line
        index, tag = block % sets, block // sets
        if tags[index] == tag:
            out.append("H")
        else:
            tags[index] = tag
            out.append("M")
    return "".join(out)"""),
    ("run", """assert hm_trace([0, 4, 64, 8, 0, 128, 64]) == "MHMMHMM"
assert hm_trace([0, 16, 32, 48, 0, 16, 32, 48]) == "MMMMHHHH"
c = DirectMappedCache(sets=4, line=16)
addrs = [0, 20, 64, 84, 0, 20, 300, 4]
expect = "".join("H" if c.access(a) else "M" for a in addrs)
assert hm_trace(addrs) == expect
print('통과')"""),
    ("sol", """0, 64, 128은 집합이 하나로 겹쳐 서로 밀어낸다. 0, 16, 32, 48은 서로 다른 집합 넷에 들어가 두 번째 바퀴에서 모두 적중한다. 셋째 점검은 준비 셀의 클래스와 같은 결과인지 본다."""),
    ("md", """## 3. LRU 집합 하나

칸이 `ways`개인 집합 하나에 태그를 차례로 넣을 때 실패 횟수를 돌려주는 `lru_misses(tags, ways)`를 쓴다. 칸이 다 찼으면 가장 오래 쓰지 않은 태그를 내보낸다.

<details><summary>힌트</summary>

리스트 앞쪽을 가장 오래된 것으로 둔다. 적중하면 `remove` 뒤 `append`, 실패하면 꽉 찼을 때 `pop(0)` 뒤 `append`.

</details>"""),
    ("todo", """def lru_misses(tags, ways):
    return ...""", """def lru_misses(tags, ways):
    order, misses = [], 0
    for t in tags:
        if t in order:
            order.remove(t)
        else:
            misses += 1
            if len(order) == ways:
                order.pop(0)
        order.append(t)
    return misses"""),
    ("run", """assert lru_misses(list("ABACBA"), 2) == 5
assert lru_misses(list("ABCABC"), 2) == 6 and lru_misses(list("ABCABC"), 3) == 3
assert lru_misses(list("AAAA"), 1) == 1 and lru_misses([], 4) == 0
print('통과')"""),
    ("sol", """A, B, C를 돌아가며 쓰면 칸이 2개일 때 6번 모두 실패하고, 3개면 처음 세 번만 실패한다. 8-6절의 2-길과 4-길 비교와 같은 현상이다."""),
    ("md", """## 4. 행 우선과 열 우선의 적중률

n × n `int`(4바이트) 배열을 행 우선(`"row"`) 또는 열 우선(`"col"`)으로 읽을 때의 주소 목록을 만드는 `grid_addrs(n, order)`를 쓴다. 배열은 C처럼 행 우선으로 저장되어 `grid[r][c]`의 주소는 `(r * n + c) * 4`다.

<details><summary>힌트</summary>

`"row"`면 바깥 반복이 r, `"col"`이면 바깥 반복이 c다.

</details>"""),
    ("todo", """def grid_addrs(n, order):
    return ...""", """def grid_addrs(n, order):
    if order == "row":
        return [(r * n + c) * 4 for r in range(n) for c in range(n)]
    return [(r * n + c) * 4 for c in range(n) for r in range(n)]"""),
    ("run", """def rate(n, order):
    cache = SetAssocCache(64, 12)
    for a in grid_addrs(n, order):
        cache.access(a)
    return cache.rate()


assert grid_addrs(2, "row") == [0, 4, 8, 12] and grid_addrs(2, "col") == [0, 8, 4, 12]
assert rate(256, "row") == 0.9375 and rate(256, "col") == 0.0
assert rate(64, "row") == 0.9375 and rate(64, "col") == 0.9375
print(rate(128, "col"))
print('통과')"""),
    ("sol", """64 × 64 배열(16KiB)은 48KiB 캐시에 통째로 들어가므로 열 우선으로 읽어도 줄이 밀려나지 않는다. 그래서 적중률이 같다. 256 × 256(256KiB)에서는 열 우선이 0이 된다. 128 × 128의 결과도 확인해 보자. 순회 순서의 차이는 배열이 캐시보다 클 때 드러난다."""),
    ("md", """## 5. 쓰기 횟수

캐시가 충분히 커서 아무 줄도 밀려나지 않는다고 하자. 주소 목록에 차례로 쓴 뒤 마지막에 flush할 때, 즉시 쓰기와 나중 쓰기의 메모리 쓰기 횟수를 `(through, back)`으로 돌려주는 `write_counts(addrs, line)`를 쓴다.

<details><summary>힌트</summary>

즉시 쓰기는 쓸 때마다 한 번이다. 나중 쓰기는 더티가 된 서로 다른 줄의 수만큼이다.

</details>"""),
    ("todo", """def write_counts(addrs, line=64):
    return ...""", """def write_counts(addrs, line=64):
    return len(addrs), len({a // line for a in addrs})"""),
    ("run", """assert write_counts([0x100] * 1000) == (1000, 1)
assert write_counts(list(range(0, 4096, 4))) == (1024, 64)
assert write_counts(list(range(0, 4096, 64))) == (64, 64)
assert write_counts([0, 32, 64, 96], line=32) == (4, 4)
print('통과')"""),
    ("sol", """64바이트씩 건너뛰며 쓰면 줄마다 한 번 쓰므로 두 방식의 횟수가 같다. 나중 쓰기의 이득은 같은 줄에 여러 번 쓸 때 생긴다. 다만 나중 쓰기의 한 번은 줄 전체를 옮긴다는 점을 기억하자."""),
    ("md", """## 정리

캐시는 지역성에 기대어 작은 저장소로 큰 메모리를 흉내 낸다. 주소의 비트가 어느 집합에 들어갈지 정하고, 길 수와 교체 정책이 충돌을 견디는 힘을 정한다. 9장에서는 CPU 위에서 여러 프로그램을 감독하는 운영체제로 넘어간다."""),
]
