CELLS = [
    ("md", """# 24장 실습 · 작은 컴퓨터 완성하기

원고 24장의 명령 형식(16비트 워드, 위 8비트 연산 코드, 아래 8비트 피연산자)으로 어셈블러와 커널의 핵심 부품을 직접 만든다. 마지막에는 새 프로그램을 어셈블리로 써서 이 컴퓨터에서 돌린다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. Python 3.12 표준 라이브러리만 쓴다.

| 연산 코드 | 명령 | 동작 |
|---|---|---|
| 0 | HALT | 멈춘다 |
| 1 | LOADI n | ACC ← n |
| 2 | LOAD a | ACC ← 메모리[a] |
| 3 | STORE a | 메모리[a] ← ACC |
| 4 | ADD a | ACC ← ACC + 메모리[a] |
| 5 | SUB a | ACC ← ACC − 메모리[a] |
| 6 | JMP a | PC ← a |
| 7 | JZ a | ACC가 0이면 PC ← a |
| 8 | OUT | ACC를 출력한다 |"""),
    ("run", """OPCODES = {"HALT": 0, "LOADI": 1, "LOAD": 2, "STORE": 3, "ADD": 4, "SUB": 5, "JMP": 6, "JZ": 7, "OUT": 8}
NAMES = {v: k for k, v in OPCODES.items()}
NEEDS_OPERAND = {"LOADI", "LOAD", "STORE", "ADD", "SUB", "JMP", "JZ"}
PAGE = 16

def parse(source):
    lines = []
    for no, raw in enumerate(source.splitlines(), 1):
        text = raw.split(";")[0].strip()
        if not text:
            continue
        label = None
        if ":" in text:
            label, text = (part.strip() for part in text.split(":", 1))
        lines.append((no, label, text.split()))
    return lines

def run(memory, limit=1000):
    acc = pc = 0
    out = []
    for step in range(1, limit + 1):
        word = memory[pc]
        op, a = word >> 8, word & 0xFF
        pc += 1
        if op == 0:
            return out
        if op == 1:
            acc = a
        elif op == 2:
            acc = memory[a]
        elif op == 3:
            memory[a] = acc
        elif op == 4:
            acc = (acc + memory[a]) & 0xFFFF
        elif op == 5:
            acc = (acc - memory[a]) & 0xFFFF
        elif op == 6:
            pc = a
        elif op == 7 and acc == 0:
            pc = a
        elif op == 8:
            out.append(acc)
    raise RuntimeError("명령 수 한도를 넘었다")

PROG_A = '''
loop:  LOAD n
       OUT
       SUB one
       STORE n
       JZ done
       JMP loop
done:  HALT
n:     .word 3
one:   .word 1
'''
print(len(parse(PROG_A)))"""),
    ("md", """## 1. 명령 한 줄을 워드로

`encode(op, operand)`는 니모닉과 주소를 받아 워드(정수)를 돌려준다. 피연산자가 없는 명령은 주소를 0으로 받는다.

<details><summary>힌트</summary>

연산 코드를 8비트 왼쪽으로 밀고 피연산자를 아래 8비트에 넣는다.

</details>"""),
    ("todo", """def encode(op, operand):
    ...""", """def encode(op, operand):
    return OPCODES[op] << 8 | operand"""),
    ("run", """assert encode("ADD", 8) == 0x0408 and encode("LOAD", 7) == 0x0207
assert encode("OUT", 0) == 0x0800 and encode("JZ", 255) == 0x07FF and encode("LOADI", 5) == 0x0105
print('통과')"""),
    ("sol", """`ADD 8`은 4 × 256 + 8 = 1032, 16진수로 `0408`이다."""),
    ("md", """## 2. 역어셈블러

`disasm(word)`는 워드를 `"LOAD 7"`처럼 사람이 읽는 문자열로 바꾼다. `HALT`와 `OUT`은 주소 없이 이름만 쓴다.

<details><summary>힌트</summary>

`word >> 8`이 연산 코드, `word & 0xFF`가 피연산자다.

</details>"""),
    ("todo", """def disasm(word):
    ...""", """def disasm(word):
    op, a = NAMES[word >> 8], word & 0xFF
    return op if op in ("HALT", "OUT") else f"{op} {a}\""""),
    ("run", """assert [disasm(w) for w in (0x0207, 0x0800, 0x0410, 0x0000, 0x0103)] == ["LOAD 7", "OUT", "ADD 16", "HALT", "LOADI 3"]
print('통과')"""),
    ("sol", """`0x0410`의 아래 8비트 `0x10`은 10진수 16이다. 데이터 워드 `0x0003`도 명령으로 읽으면 `HALT`가 된다."""),
    ("md", """## 3. 1단계: 기호 표

`parse`가 돌려준 `(행 번호, 레이블, 낱말 목록)` 목록을 받아 레이블 → 주소 딕셔너리를 돌려주는 `first_pass(lines)`를 만든다. 낱말이 있는 줄만 주소를 하나 차지한다. 같은 레이블이 두 번 나오면 `ValueError`를 낸다.

<details><summary>힌트</summary>

주소 계수기를 0에서 시작해 낱말이 있는 줄마다 1씩 늘린다. 레이블은 계수기를 늘리기 전에 적는다.

</details>"""),
    ("todo", """def first_pass(lines):
    ...""", """def first_pass(lines):
    symbols, addr = {}, 0
    for no, label, words in lines:
        if label:
            if label in symbols:
                raise ValueError(f"{no}행: 레이블 {label!r}가 두 번 정의됐다")
            symbols[label] = addr
        if words:
            addr += 1
    return symbols"""),
    ("run", """assert first_pass(parse(PROG_A)) == {'loop': 0, 'done': 6, 'n': 7, 'one': 8}
assert first_pass(parse("a: OUT\\n; 주석\\n\\nb: HALT")) == {'a': 0, 'b': 1}
try:
    first_pass(parse("x: OUT\\nx: HALT"))
    raise AssertionError("중복 레이블을 잡지 못했다")
except ValueError:
    pass
print('통과')"""),
    ("sol", """주석 줄과 빈 줄은 `parse`가 이미 빼므로 주소를 차지하지 않는다. 기호 표가 있으므로 2단계에서 뒤쪽 레이블도 찾을 수 있다."""),
    ("md", """## 4. 2단계: 기계어

`assemble(source)`는 기계어 워드 목록을 돌려준다. `.word n`은 n을 그대로 넣는다. 피연산자는 숫자면 그대로, 이름이면 기호 표에서 찾는다. 모르는 명령, 피연산자 개수가 틀린 명령, 정의되지 않은 레이블, 0~255 밖의 주소는 `ValueError`를 낸다.

<details><summary>힌트</summary>

니모닉은 `upper()`로 맞추고, 워드는 1번에서 만든 `encode`로 만든다.

</details>"""),
    ("todo", """def assemble(source):
    ...""", """def assemble(source):
    lines = parse(source)
    symbols = first_pass(lines)
    code = []
    for no, label, words in lines:
        if not words:
            continue
        op, args = words[0].upper(), words[1:]
        if op == ".WORD":
            code.append(int(args[0]) & 0xFFFF)
            continue
        if op not in OPCODES:
            raise ValueError(f"{no}행: 알 수 없는 명령 {words[0]!r}")
        if (op in NEEDS_OPERAND) != bool(args):
            raise ValueError(f"{no}행: {op}의 피연산자 개수가 틀렸다")
        operand = 0
        if args:
            name = args[0]
            if name.isdigit():
                operand = int(name)
            elif name in symbols:
                operand = symbols[name]
            else:
                raise ValueError(f"{no}행: 정의되지 않은 레이블 {name!r}")
        if not 0 <= operand <= 255:
            raise ValueError(f"{no}행: 주소가 0~255 밖이다({operand})")
        code.append(encode(op, operand))
    return code"""),
    ("run", """code_a = assemble(PROG_A)
assert code_a == [0x0207, 0x0800, 0x0508, 0x0307, 0x0706, 0x0600, 0x0000, 3, 1]
assert run(code_a + [0] * 7) == [3, 2, 1]
for bad in ("LAOD 1", "LOAD x", "OUT 3", "JMP 300", "LOAD"):
    try:
        assemble(bad)
        raise AssertionError(f"{bad!r}를 잡지 못했다")
    except ValueError:
        pass
print('통과')"""),
    ("sol", """오류를 행 번호와 함께 내면 실행 전에 고칠 곳을 바로 찾는다. 이 검사가 없으면 `LAOD` 같은 오타가 엉뚱한 워드가 되어 실행 중에야 드러난다."""),
    ("md", """## 5. 주소 변환

`translate(page_table, vaddr)`는 페이지 표(페이지 → 프레임 딕셔너리)로 가상 주소를 물리 주소로 바꾼다. 페이지 표에 없는 페이지면 그 프로세스의 주소 공간 밖이므로 `InvalidAccess(vaddr)`를 낸다. 페이지 크기는 `PAGE`(16)다.

<details><summary>힌트</summary>

`page, offset = divmod(vaddr, PAGE)`로 나눈다.

</details>"""),
    ("run", """class InvalidAccess(Exception):
    pass"""),
    ("todo", """def translate(page_table, vaddr):
    ...""", """def translate(page_table, vaddr):
    page, offset = divmod(vaddr, PAGE)
    if page not in page_table:
        raise InvalidAccess(vaddr)
    return page_table[page] * PAGE + offset"""),
    ("run", """assert translate({0: 1}, 7) == 23 and translate({0: 3}, 7) == 55
assert translate({0: 2, 1: 0}, 17) == 1
try:
    translate({0: 3}, 40)
    raise AssertionError("잘못된 접근을 내지 않았다")
except InvalidAccess as e:
    assert e.args[0] == 40
print('통과')"""),
    ("sol", """같은 가상 주소 7이 페이지 표에 따라 23과 55로 갈린다. 페이지 표에 없는 프레임은 그 프로세스가 가리킬 방법이 없다."""),
    ("md", """## 6. 문맥 교환

`cpu`는 `{"pc": …, "acc": …}` 딕셔너리이고 PCB는 `pc`, `acc` 속성을 가진 객체다. `context_switch(cpu, out_pcb, in_pcb)`는 지금 레지스터를 `out_pcb`에 저장하고 `in_pcb`의 값을 레지스터에 복원한다.

<details><summary>힌트</summary>

저장을 먼저, 복원을 나중에 한다. 순서를 바꾸면 나가는 프로세스의 값이 지워진다.

</details>"""),
    ("run", """class PCB:
    def __init__(self, name, pc=0, acc=0):
        self.name, self.pc, self.acc = name, pc, acc"""),
    ("todo", """def context_switch(cpu, out_pcb, in_pcb):
    ...""", """def context_switch(cpu, out_pcb, in_pcb):
    out_pcb.pc, out_pcb.acc = cpu["pc"], cpu["acc"]
    cpu["pc"], cpu["acc"] = in_pcb.pc, in_pcb.acc"""),
    ("run", """a, b = PCB("A"), PCB("B", pc=0, acc=0)
cpu = {"pc": 3, "acc": 2}
context_switch(cpu, a, b)
assert (a.pc, a.acc) == (3, 2) and cpu == {"pc": 0, "acc": 0}
cpu["pc"], cpu["acc"] = 3, 10
context_switch(cpu, b, a)
assert (b.pc, b.acc) == (3, 10) and cpu == {"pc": 3, "acc": 2}
print('통과')"""),
    ("sol", """원고 24-7절 시각 3과 6의 교환과 같다. ACC를 빼먹으면 24-8절처럼 A가 B의 10을 자기 값으로 쓴다."""),
    ("md", """## 7. 새 프로그램: 1부터 4까지의 합

이 컴퓨터의 어셈블리로 4 + 3 + 2 + 1을 계산해 `OUT`으로 한 번만 내보내고 멈추는 프로그램 `SUM_SRC`를 쓴다. 데이터는 `.word`로 둔다.

<details><summary>힌트</summary>

`sum`에 `i`를 더하고 `i`에서 1을 빼는 반복을 만든다. `i`가 0이 되면 `JZ`로 반복을 빠져나와 `sum`을 출력한다.

</details>"""),
    ("todo", """SUM_SRC = ...""", """SUM_SRC = '''
loop:  LOAD sum
       ADD i
       STORE sum
       LOAD i
       SUB one
       STORE i
       JZ done
       JMP loop
done:  LOAD sum
       OUT
       HALT
sum:   .word 0
i:     .word 4
one:   .word 1
'''"""),
    ("run", """code = assemble(SUM_SRC)
assert len(code) <= 16, "한 페이지(16워드) 안에 들어가야 한다"
assert run(code + [0] * (16 - len(code))) == [10]
print([disasm(w) for w in code[:3]])
print('통과')"""),
    ("sol", """반복마다 `sum += i`, `i -= 1`을 하고, `i`가 0이 되면 `JZ done`으로 빠져나온다. 14워드라 한 페이지에 들어가므로 원고의 커널에서 프로세스 C로 함께 돌릴 수도 있다."""),
]
