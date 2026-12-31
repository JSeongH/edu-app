CELLS = [
    ("md", """# 13장 실습 · 주소 변환과 페이지 교체

13장의 주소 변환, FIFO·OPT 교체, 상수 시간 LRU를 직접 구현한다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 페이지 크기는 늘 2의 거듭제곱이다."""),
    ("run", """from collections import deque
import random

B = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
R = [0, 1, 2, 0, 1, 3, 0, 3, 1, 2, 1]
print("준비 완료")"""),
    ("md", """## 1. 주소 나누기

`split(va, page)`는 가상 주소를 `(VPN, 오프셋)`으로 나눈다. `page`는 페이지 크기(바이트)다. 시프트와 마스크로 계산한다.

<details><summary>힌트</summary>

오프셋 비트 수는 `page.bit_length() - 1`이다. 16이면 4, 4096이면 12다.

</details>"""),
    ("todo", """def split(va, page):
    ...""", """def split(va, page):
    bits = page.bit_length() - 1
    return va >> bits, va & (page - 1)"""),
    ("run", """assert split(21, 16) == (1, 5)
assert split(4095, 4096) == (0, 4095) and split(4096, 4096) == (1, 0)
assert split(0x12345, 4096) == (0x12, 0x345)
print("통과")"""),
    ("sol", """페이지 크기가 2의 거듭제곱이므로 나눗셈과 나머지가 비트 자르기와 같다. 16진수로 쓰면 4KiB 페이지에서 아래 세 자리가 그대로 오프셋이다."""),
    ("md", """## 2. 주소 변환

`translate(va, page, table)`은 `table`(VPN → 프레임 번호 사전)로 물리 주소를 돌려준다. 표에 없는 VPN이면 `None`을 돌려준다.

<details><summary>힌트</summary>

1번의 `split`을 쓰고, 프레임 번호에 페이지 크기를 곱한 뒤 오프셋을 더한다.

</details>"""),
    ("todo", """def translate(va, page, table):
    ...""", """def translate(va, page, table):
    vpn, offset = split(va, page)
    if vpn not in table:
        return None
    return table[vpn] * page + offset"""),
    ("run", """T = {0: 3, 1: 7, 2: 5, 3: 2}
assert translate(21, 16, T) == 117
assert translate(60, 16, T) == 44
assert translate(64, 16, T) is None
assert translate(5000, 4096, {1: 2}) == 2 * 4096 + 904
print("통과")"""),
    ("sol", """오프셋은 그대로 두고 페이지 번호만 바꾼다. 표에 없는 페이지는 잘못된 접근이므로 실제 운영체제라면 그 프로세스를 끝낸다."""),
    ("md", """## 3. FIFO 부재 수

`fifo_faults(refs, frames)`는 FIFO 교체로 참조열을 처리할 때 페이지 부재 수를 돌려준다.

<details><summary>힌트</summary>

메모리에 있는 페이지 집합과 들어온 순서를 담는 `deque`를 함께 둔다. 적중해도 순서는 바꾸지 않는다.

</details>"""),
    ("todo", """def fifo_faults(refs, frames):
    ...""", """def fifo_faults(refs, frames):
    mem, order, faults = set(), deque(), 0
    for p in refs:
        if p in mem:
            continue
        faults += 1
        if len(mem) == frames:
            mem.discard(order.popleft())
        mem.add(p)
        order.append(p)
    return faults"""),
    ("run", """assert fifo_faults(R, 3) == 7
assert fifo_faults(B, 3) == 9 and fifo_faults(B, 4) == 10
assert fifo_faults([1, 1, 1], 1) == 1
print("통과")"""),
    ("sol", """프레임 3개에서 9번, 4개에서 10번이다. 벨레이디 이상이 그대로 재현된다."""),
    ("md", """## 4. 상수 시간 LRU

`LRUCache(capacity)`의 `touch(key)`는 적중이면 `True`, 부재면 `False`를 돌려준다. 해시 테이블(`dict`)과 더미 머리·꼬리 노드가 있는 이중 연결 리스트로 만들고, 리스트를 훑는 반복문을 쓰지 않는다. `order()`는 오래된 것부터 키 목록을 돌려준다(점검용).

<details><summary>힌트</summary>

리스트 앞(머리 바로 뒤)이 가장 오래 안 쓴 노드, 뒤(꼬리 바로 앞)가 가장 최근 노드다. 적중하면 노드를 떼어 꼬리 앞에 다시 붙인다. 부재이고 꽉 찼으면 머리 바로 뒤 노드를 떼고 `dict`에서도 지운다.

</details>"""),
    ("run", """class Node:
    __slots__ = ("key", "prev", "next")

    def __init__(self, key=None):
        self.key, self.prev, self.next = key, None, None

def slow_lru(refs, frames):
    recent, faults = [], 0
    for p in refs:
        if p in recent:
            recent.remove(p)
        else:
            faults += 1
            if len(recent) == frames:
                recent.pop(0)
        recent.append(p)
    return faults

rng = random.Random(13)
refs = [rng.randrange(10) for _ in range(2000)]"""),
    ("todo", """class LRUCache:
    def __init__(self, capacity):
        ...

    def touch(self, key):
        ...

    def order(self):
        ...""", """class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.nodes = {}
        self.head, self.tail = Node(), Node()
        self.head.next, self.tail.prev = self.tail, self.head

    def _unlink(self, node):
        node.prev.next, node.next.prev = node.next, node.prev

    def _push_back(self, node):
        node.prev, node.next = self.tail.prev, self.tail
        self.tail.prev.next = node
        self.tail.prev = node

    def touch(self, key):
        node = self.nodes.get(key)
        if node is not None:
            self._unlink(node)
            self._push_back(node)
            return True
        if len(self.nodes) == self.capacity:
            old = self.head.next
            self._unlink(old)
            del self.nodes[old.key]
        node = Node(key)
        self.nodes[key] = node
        self._push_back(node)
        return False

    def order(self):
        out, n = [], self.head.next
        while n is not self.tail:
            out.append(n.key)
            n = n.next
        return out"""),
    ("run", """c = LRUCache(3)
assert [c.touch(p) for p in [0, 1, 2, 0, 3]] == [False, False, False, True, False]
assert c.order() == [2, 0, 3]
c2 = LRUCache(3)
assert sum(not c2.touch(p) for p in R) == 5
c4 = LRUCache(4)
assert sum(not c4.touch(p) for p in B) == 8

c5 = LRUCache(5)
assert sum(not c5.touch(p) for p in refs) == slow_lru(refs, 5)
print("통과")"""),
    ("sol", """빠른 구현은 느리지만 확실한 구현과 결과를 대조해 확인한다. 시드를 고정한 참조열 2000개에서 부재 수가 같으면 두 구현이 같은 정책을 따른다는 강한 증거다."""),
    ("md", """## 5. OPT 부재 수

`opt_faults(refs, frames)`는 앞으로 가장 늦게 쓸 페이지를 내보내는 OPT의 부재 수를 돌려준다. 앞으로 다시 쓰지 않는 페이지가 여럿이면 아무것이나 내보내도 부재 수는 같다.

<details><summary>힌트</summary>

지금 위치 `i` 뒤의 `refs[i + 1:]`에서 각 페이지가 처음 나오는 위치를 찾는다. 없으면 리스트 길이로 둔다. 그 값이 가장 큰 페이지를 내보낸다.

</details>"""),
    ("todo", """def opt_faults(refs, frames):
    ...""", """def opt_faults(refs, frames):
    mem, faults = set(), 0
    for i, p in enumerate(refs):
        if p in mem:
            continue
        faults += 1
        if len(mem) == frames:
            future = refs[i + 1:]
            victim = max(mem, key=lambda q: (future.index(q) if q in future else len(future), q))
            mem.discard(victim)
        mem.add(p)
    return faults"""),
    ("run", """assert opt_faults(R, 3) == 5
assert [opt_faults(B, f) for f in range(1, 6)] == [12, 9, 7, 6, 5]
assert all(opt_faults(refs, f) <= slow_lru(refs, f) for f in (2, 4, 6))
print("통과")"""),
    ("sol", """OPT의 부재 수는 어떤 정책보다도 적거나 같다. 그래서 LRU가 OPT에 얼마나 가까운지가 좋은 정책의 기준이 된다."""),
    ("md", """## 6. 벨레이디 이상 찾기

`anomalies(refs, max_frames)`는 1부터 `max_frames - 1`까지의 `n` 중에서 `fifo_faults(refs, n + 1) > fifo_faults(refs, n)`인 `n`을 모두 리스트로 돌려준다.

<details><summary>힌트</summary>

리스트 컴프리헨션 하나로 된다.

</details>"""),
    ("todo", """def anomalies(refs, max_frames):
    ...""", """def anomalies(refs, max_frames):
    return [n for n in range(1, max_frames) if fifo_faults(refs, n + 1) > fifo_faults(refs, n)]"""),
    ("run", """assert anomalies(B, 6) == [3]
assert anomalies(R, 5) == []
assert anomalies([1, 2, 3], 4) == []
print("통과")"""),
    ("sol", """원고의 참조열에서는 프레임 3에서 4로 갈 때만 이상이 난다. 같은 검사를 LRU로 하면 어떤 참조열에서도 빈 리스트가 나온다. 스택 성질 때문이다."""),
]
