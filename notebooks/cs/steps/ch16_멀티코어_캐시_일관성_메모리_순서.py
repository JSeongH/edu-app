CELLS = [
    ("md", """# 16장 실습 · MESI와 저장 버퍼

캐시 줄 하나의 MESI 전이를 함수로 만들고, 거짓 공유의 무효화 수를 센다. 이어서 저장 버퍼 모형의 읽기 규칙을 만들고 장벽의 위치를 고른다. 빈칸을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체를 다시 실행한다.

이 노트북의 상태 목록 `states`는 한 캐시 줄에 대해 코어별 상태를 담는다. 예를 들어 `["S", "S", "I"]`는 코어 0과 1이 S, 코어 2가 I라는 뜻이다."""),
    ("run", """LINE = 64"""),
    ("md", """## 1. 자기 코어의 읽기

`local_read(states, c)`는 새 상태 목록과 버스 메시지(`"적중"` 또는 `"BusRd"`)를 돌려준다. 받은 목록은 바꾸지 않는다. 코어 c가 I가 아니면 적중이다. I이면 BusRd를 보내고, 다른 코어 중 I가 아닌 것은 모두 S가 된다(M은 되쓴 뒤 S). 다른 사본이 있었으면 c는 S, 없었으면 E다.

<details><summary>힌트</summary>

`new = list(states)`로 복사한 뒤, 다른 코어 중 I가 아닌 것이 하나라도 있었는지 기억한다.

</details>"""),
    ("todo", """def local_read(states, c):
    ...""", """def local_read(states, c):
    if states[c] != "I":
        return list(states), "적중"
    new = list(states)
    shared = False
    for o in range(len(new)):
        if o != c and new[o] != "I":
            new[o] = "S"
            shared = True
    new[c] = "S" if shared else "E"
    return new, "BusRd\""""),
    ("run", """assert local_read(["I", "I"], 0) == (["E", "I"], "BusRd")
assert local_read(["E", "I"], 1) == (["S", "S"], "BusRd")
assert local_read(["I", "M", "I"], 2) == (["I", "S", "S"], "BusRd")
assert local_read(["S", "S"], 0) == (["S", "S"], "적중")
s = ["I", "I"]; local_read(s, 0); assert s == ["I", "I"]
print('통과')"""),
    ("sol", """I가 아닌 다른 코어는 E든 M이든 S로 내려간다. M이었던 코어는 그 전에 메모리에 되써서 새로 읽는 코어가 최신 값을 받게 한다. 사본이 하나라도 있었으면 나도 S, 없었으면 혼자 가진 E다."""),
    ("md", """## 2. 자기 코어의 쓰기

`local_write(states, c)`는 새 상태 목록과 메시지를 돌려준다. M이면 `"적중"`, E이면 `"적중(E→M)"`(버스 없음), S이면 `"BusUpgr"`, I이면 `"BusRdX"`다. 버스를 쓴 경우 다른 코어는 모두 I가 되고 c는 M이 된다.

<details><summary>힌트</summary>

버스를 쓰는 두 경우는 다른 코어를 모두 I로 바꾸는 부분이 같다. 메시지만 처음 상태로 고른다.

</details>"""),
    ("todo", """def local_write(states, c):
    ...""", """def local_write(states, c):
    s = states[c]
    new = list(states)
    if s == "M":
        return new, "적중"
    if s == "E":
        new[c] = "M"
        return new, "적중(E→M)"
    for o in range(len(new)):
        if o != c:
            new[o] = "I"
    new[c] = "M"
    return new, "BusUpgr" if s == "S" else "BusRdX\""""),
    ("run", """assert local_write(["E", "I"], 0) == (["M", "I"], "적중(E→M)")
assert local_write(["S", "S", "S"], 1) == (["I", "M", "I"], "BusUpgr")
assert local_write(["I", "M"], 0) == (["M", "I"], "BusRdX")
assert local_write(["M", "I"], 0) == (["M", "I"], "적중")
print('통과')"""),
    ("sol", """E는 다른 사본이 없다는 정보를 갖고 있어 버스 없이 M이 된다. S는 다른 사본이 있을 수 있으니 BusUpgr로 지우고, I는 값도 없으니 BusRdX로 가져오면서 지운다."""),
    ("md", """## 3. 거짓 공유 세기

`traffic(trace, cores)`는 `(코어, "read"|"write", 주소)`의 목록을 차례로 실행하고 `(버스 메시지 수, 무효화 수)`를 돌려준다. 줄 번호는 `주소 // LINE`이고 줄마다 상태 목록을 따로 둔다. 메시지가 `"BusRd"`, `"BusUpgr"`, `"BusRdX"`이면 버스 1회다. 무효화 수는 쓰기 때문에 I가 아니던 다른 코어가 I로 바뀐 횟수다.

<details><summary>힌트</summary>

줄별 상태는 `lines.setdefault(addr // LINE, ["I"] * cores)`로 꺼낸다. 쓰기 전에 다른 코어 중 I가 아닌 수를 세 두면 무효화 수가 된다.

</details>"""),
    ("todo", """def traffic(trace, cores=2):
    ...""", """def traffic(trace, cores=2):
    lines, bus, inval = {}, 0, 0
    for c, op, addr in trace:
        key = addr // LINE
        states = lines.setdefault(key, ["I"] * cores)
        if op == "read":
            new, msg = local_read(states, c)
        else:
            before = sum(1 for o in range(cores) if o != c and states[o] != "I")
            new, msg = local_write(states, c)
            if msg in ("BusUpgr", "BusRdX"):
                inval += before
        if msg in ("BusRd", "BusUpgr", "BusRdX"):
            bus += 1
        lines[key] = new
    return bus, inval"""),
    ("run", """same = [(i % 2, "write", 8 * (i % 2)) for i in range(20)]
apart = [(i % 2, "write", 64 * (i % 2)) for i in range(20)]
assert traffic(same) == (20, 19)
assert traffic(apart) == (2, 0)
assert traffic([(0, "read", 0), (1, "read", 4), (1, "write", 4)]) == (3, 1)
print('통과', traffic(same), traffic(apart))"""),
    ("sol", """주소 0과 8은 같은 줄 0에 있어서 두 코어가 번갈아 쓸 때마다 상대의 사본을 지운다. 주소 64는 줄 1이라 두 코어가 각자 자기 줄을 M으로 가진 채 적중한다. 마지막 점검은 둘이 같은 줄을 S로 나눠 가진 뒤 한쪽이 쓰는 경우로, BusUpgr 한 번에 무효화가 한 번이다."""),
    ("md", """## 4. 저장 버퍼에서 읽기

`load(buffer, memory, addr)`는 저장 버퍼(`(주소, 값)` 튜플들, 앞이 오래된 것)에 addr가 있으면 가장 최근 값을, 없으면 `memory[addr]`를 돌려준다.

<details><summary>힌트</summary>

버퍼를 뒤에서부터 보거나, 같은 주소의 값을 모두 모아 마지막 것을 쓴다.

</details>"""),
    ("todo", """def load(buffer, memory, addr):
    ...""", """def load(buffer, memory, addr):
    for a, v in reversed(buffer):
        if a == addr:
            return v
    return memory[addr]"""),
    ("run", """mem = {"x": 0, "y": 5}
assert load((("x", 1), ("x", 2)), mem, "x") == 2
assert load((("x", 1),), mem, "y") == 5
assert load((), mem, "x") == 0
print('통과')"""),
    ("sol", """같은 주소에 저장이 여러 번 있으면 가장 나중 것이 자기 코어가 본 마지막 쓰기다. 버퍼에 없을 때만 메모리를 읽는다. 다른 코어의 버퍼는 보지 않는다는 점이 재배치의 원인이다."""),
    ("md", """## 5. 모든 실행 펼치기

아래 셀은 16-6절의 열거기다. 읽기에 앞에서 만든 `load`를 쓴다. `fifo=False`이면 버퍼의 아무 항목이나 먼저 메모리에 반영할 수 있는 약한 모형이다."""),
    ("run", """def all_outcomes(progs, buffered=True, fifo=True):
    results = set()

    def go(pcs, bufs, mem, regs):
        moved = False
        for i, prog in enumerate(progs):
            if pcs[i] < len(prog) and not (prog[pcs[i]][0] == "fence" and bufs[i]):
                moved = True
                op, *args = prog[pcs[i]]
                p2 = pcs[:i] + (pcs[i] + 1,) + pcs[i + 1:]
                if op == "st" and buffered:
                    go(p2, bufs[:i] + (bufs[i] + (tuple(args),),) + bufs[i + 1:], mem, regs)
                elif op == "st":
                    go(p2, bufs, {**mem, args[0]: args[1]}, regs)
                elif op == "ld":
                    go(p2, bufs, mem, {**regs, args[1]: load(bufs[i], mem, args[0])})
                else:
                    go(p2, bufs, mem, regs)
            for k in (range(1) if fifo else range(len(bufs[i]))):
                if k < len(bufs[i]):
                    moved = True
                    addr, val = bufs[i][k]
                    rest = bufs[i][:k] + bufs[i][k + 1:]
                    go(pcs, bufs[:i] + (rest,) + bufs[i + 1:], {**mem, addr: val}, regs)
        if not moved:
            results.add(" ".join(f"{r}={v}" for r, v in sorted(regs.items())))

    go((0,) * len(progs), ((),) * len(progs), {"x": 0, "y": 0}, {})
    return sorted(results)

MP = [[("st", "x", 1), ("st", "y", 1)],
      [("ld", "y", "r0"), ("ld", "x", "r1")]]
print(all_outcomes(MP, fifo=False))"""),
    ("md", """순서 없는 버퍼에서는 MP 시험의 `r0=1 r1=0`(깃발은 1인데 데이터는 0)이 나온다. 코어 0의 프로그램에 `("fence",)`를 **한 개만** 넣어 이 결과를 없앤 `MP_FIXED`를 만든다. 코어 1은 읽기만 하므로 그대로 둔다.

<details><summary>힌트</summary>

데이터 저장이 메모리에 반영된 뒤에야 깃발 저장이 버퍼에 들어가게 한다.

</details>"""),
    ("todo", """MP_FIXED = ...""", """MP_FIXED = [[("st", "x", 1), ("fence",), ("st", "y", 1)],
            [("ld", "y", "r0"), ("ld", "x", "r1")]]"""),
    ("run", """assert sum(op[0] == "fence" for core in MP_FIXED for op in core) == 1
assert MP_FIXED[1] == MP[1]
assert "r0=1 r1=0" not in all_outcomes(MP_FIXED, fifo=False)
assert all_outcomes(MP_FIXED, fifo=False) == ["r0=0 r1=0", "r0=0 r1=1", "r0=1 r1=1"]
print('통과')"""),
    ("sol", """장벽을 두 저장 사이에 넣으면 `x = 1`이 메모리에 반영되기 전에는 `y = 1`이 버퍼에 들어가지도 못한다. 그래서 코어 1이 y를 1로 봤다면 x도 이미 1이다. 장벽을 두 저장 앞이나 뒤에 넣으면 두 저장이 같은 버퍼에 함께 머물러 순서 없이 내보내질 수 있다."""),
    ("md", """## 6. 한쪽 장벽의 결과 예측

SB 시험에서 코어 0에만 저장과 읽기 사이에 장벽을 넣었다. 선입선출 저장 버퍼 모형에서 나올 결과를 **직접 예측해** 정렬된 문자열 목록으로 적는다. 열거기를 돌려 답을 베끼지 말고 먼저 손으로 따져 본다.

<details><summary>힌트</summary>

장벽은 자기 버퍼만 비운다. 코어 1의 `y = 1`은 여전히 버퍼에 머물 수 있다.

</details>"""),
    ("todo", """predicted = ...""", """predicted = ["r0=0 r1=0", "r0=0 r1=1", "r0=1 r1=0", "r0=1 r1=1"]"""),
    ("run", """SB_ONE = [[("st", "x", 1), ("fence",), ("ld", "y", "r0")],
          [("st", "y", 1), ("ld", "x", "r1")]]
assert predicted == all_outcomes(SB_ONE), all_outcomes(SB_ONE)
print('통과')"""),
    ("sol", """네 결과가 모두 나온다. 코어 1이 `y = 1`을 버퍼에 둔 채 x를 0으로 읽고, 그 뒤 코어 0이 x를 반영하고 y를 읽으면 y도 0이다. 둘 다 0인 결과를 없애려면 두 코어 모두에 장벽이 필요하다."""),
]
