CELLS = [
    ("md", """# 7장 실습 · 호출 스택

7장의 `StackCPU`(6장 `TinyCPU` + `OUT` + `CALL`·`RET`·`PUSH`·`POP`)로 호출 스택을 다룬다. 빈칸 `...`을 채우고 바로 아래 점검 셀을 실행한다. `gcc -S` 실습은 원고 7-5·7-6절을 Linux나 WSL 터미널에서 따라 한다. 이 노트북은 Python 3.12 표준 라이브러리만 쓴다."""),
    ("run", """HALT, LOADI, LOAD, STORE, ADD, SUB, JMP, JZ = range(8)
OPNAMES = {HALT: "HALT", LOADI: "LOADI", LOAD: "LOAD", STORE: "STORE",
           ADD: "ADD", SUB: "SUB", JMP: "JMP", JZ: "JZ"}


class TinyCPU:
    \"\"\"누산기 하나, 메모리 256칸(칸마다 0~255), 명령 하나는 [연산 코드, 피연산자] 두 칸.\"\"\"

    def __init__(self, program, size=256):
        self.mem = [0] * size
        self.mem[:len(program)] = program
        self.pc = 0          # 프로그램 카운터: 다음에 읽을 명령의 주소
        self.acc = 0         # 누산기
        self.ir = 0          # 명령 레지스터: 방금 읽은 연산 코드
        self.arg = 0         # 방금 읽은 피연산자
        self.halted = False
        self.steps = 0

    def fetch(self):
        self.ir = self.mem[self.pc]
        self.arg = self.mem[self.pc + 1]
        self.pc = (self.pc + 2) % len(self.mem)

    def execute(self):
        op, a = self.ir, self.arg
        if op == HALT:
            self.halted = True
        elif op == LOADI:
            self.acc = a
        elif op == LOAD:
            self.acc = self.mem[a]
        elif op == STORE:
            self.mem[a] = self.acc
        elif op == ADD:
            self.acc = (self.acc + self.mem[a]) % 256
        elif op == SUB:
            self.acc = (self.acc - self.mem[a]) % 256
        elif op == JMP:
            self.pc = a
        elif op == JZ:
            if self.acc == 0:
                self.pc = a
        else:
            raise ValueError(f"알 수 없는 명령 {op} (주소 {self.pc - 2})")

    def step(self):
        here = self.pc
        self.fetch()
        self.execute()
        self.steps += 1
        return here

    def run(self, limit=1000, trace=False):
        while not self.halted and self.steps < limit:
            here = self.step()
            if trace:
                name = OPNAMES.get(self.ir, f"?{self.ir}")
                print(f"{here:3} {name:<5} {self.arg:3} | acc={self.acc:3} pc={self.pc:3}")
        return self


OUT = 8
OPNAMES[OUT] = "OUT"


class OutCPU(TinyCPU):
    def __init__(self, program, size=256):
        super().__init__(program, size)
        self.out = []

    def execute(self):
        if self.ir == OUT:
            self.out.append(self.acc)
        else:
            super().execute()


CALL, RET, PUSH, POP = 9, 10, 11, 12
OPNAMES.update({CALL: "CALL", RET: "RET", PUSH: "PUSH", POP: "POP"})


class StackCPU(OutCPU):
    def __init__(self, program, size=256, stack_limit=200):
        super().__init__(program, size)
        self.sp = size                  # 비어 있으면 메모리 끝 바로 다음
        self.stack_limit = stack_limit  # 스택은 이 주소 밑으로 자랄 수 없다
        self.max_depth = 0              # 가장 많이 쌓였을 때의 칸 수

    def push(self, value):
        if self.sp - 1 < self.stack_limit:
            raise RuntimeError(f"스택 넘침 (SP={self.sp})")
        self.sp -= 1
        self.mem[self.sp] = value
        self.max_depth = max(self.max_depth, len(self.mem) - self.sp)

    def pop(self):
        if self.sp >= len(self.mem):
            raise RuntimeError("빈 스택에서 꺼냄")
        value = self.mem[self.sp]
        self.sp += 1
        return value

    def stack(self):
        return self.mem[self.sp:][::-1]   # 바닥부터 맨 위까지

    def execute(self):
        if self.ir == CALL:
            self.push(self.pc)
            self.pc = self.arg
        elif self.ir == RET:
            self.pc = self.pop()
        elif self.ir == PUSH:
            self.push(self.acc)
        elif self.ir == POP:
            self.acc = self.pop()
        else:
            super().execute()


print('준비 완료:', StackCPU([LOADI, 7, OUT, 0, HALT, 0]).run().out)"""),
    ("md", """## 1. 호출 스택 시뮬레이션

`events`는 `("call", 반환 주소)`와 `("ret",)`의 목록이다. 리스트를 스택으로 써서 `ret`마다 돌아갈 주소를 모은 목록과, 가장 깊었을 때의 깊이를 `(returns, max_depth)`로 돌려준다.

<details><summary>힌트</summary>

`call`이면 `append`하고 깊이를 갱신한다. `ret`이면 `pop`한 값을 `returns`에 붙인다.

</details>"""),
    ("todo", """def call_trace(events):
    return ...""", """def call_trace(events):
    stack, returns, deepest = [], [], 0
    for e in events:
        if e[0] == "call":
            stack.append(e[1])
            deepest = max(deepest, len(stack))
        else:
            returns.append(stack.pop())
    return returns, deepest"""),
    ("run", """assert call_trace([("call", 4), ("ret",), ("call", 8), ("ret",)]) == ([4, 8], 1)
assert call_trace([("call", 4), ("call", 50), ("ret",), ("call", 50), ("ret",), ("ret",)]) == ([50, 50, 4], 2)
assert call_trace([]) == ([], 0)
print('통과')"""),
    ("sol", """나중에 넣은 반환 주소가 먼저 나온다. 두 번째 예에서 안쪽 호출 둘이 50번지로 돌아간 뒤에야 바깥 호출이 4번지로 돌아간다."""),
    ("md", """## 2. 넘치지 않는 가장 큰 깊이

7-4절 재귀 서브루틴은 n > 0인 호출마다 `frame`칸, 마지막 f(0)이 `base`칸을 쓴다. 스택이 `size`칸일 때 끝까지 실행할 수 있는 가장 큰 n을 돌려준다. 하나도 못 쓰면 -1이다.

<details><summary>힌트</summary>

frame × n + base ≤ size를 n에 대해 푼다. 정수 나눗셈을 쓴다.

</details>"""),
    ("todo", """def max_n(size, frame=2, base=1):
    return ...""", """def max_n(size, frame=2, base=1):
    if size < base:
        return -1
    return (size - base) // frame"""),
    ("run", """assert max_n(56) == 27 and max_n(26) == 12 and max_n(1) == 0 and max_n(0) == -1
assert max_n(100, frame=3, base=2) == 32


def really_runs(n, limit_addr):
    cpu = StackCPU(RECURSIVE, stack_limit=limit_addr)
    cpu.mem[5] = n
    try:
        cpu.run(limit=10000)
        return True
    except RuntimeError:
        return False


RECURSIVE = [0] * 56
RECURSIVE[0:10] = [LOADI, 1, STORE, 102, LOADI, 3, CALL, 40, HALT, 0]
RECURSIVE[40:56] = [JZ, 54, OUT, 0, PUSH, 0, SUB, 102, CALL, 40, POP, 0, OUT, 0, RET, 0]
for lim in (200, 230, 250):
    n = max_n(256 - lim)
    assert really_runs(n, lim) and not really_runs(n + 1, lim)
print('통과')"""),
    ("sol", """2n + 1 ≤ 56에서 n ≤ 27.5이므로 27이다. 점검 셀은 계산한 n은 실제로 끝나고 n + 1은 스택 넘침이 나는지 가상 CPU로 직접 확인한다."""),
    ("md", """## 3. 서브루틴 쓰기: 누산기를 세 배로

40번지에 누산기를 세 배로 만들고 돌아가는 서브루틴을 둔 프로그램 `TRIPLE_PROG`를 쓴다. 0번지의 주 프로그램은 5를 세 배 해 100번지에, 7을 세 배 해 101번지에 저장하고 멈춘다. 서브루틴은 110번지를 임시 칸으로 쓴다.

<details><summary>힌트</summary>

서브루틴: `STORE 110`, `ADD 110`, `ADD 110`, `RET`. 주 프로그램: `LOADI 5`, `CALL 40`, `STORE 100`, … 리스트 길이를 48 이상으로 만들고 40번지부터 채운다.

</details>"""),
    ("todo", """TRIPLE_PROG = [0] * 48
TRIPLE_PROG[0:14] = [...]
TRIPLE_PROG[40:48] = [...]""", """TRIPLE_PROG = [0] * 48
TRIPLE_PROG[0:14] = [LOADI, 5, CALL, 40, STORE, 100,
                     LOADI, 7, CALL, 40, STORE, 101, HALT, 0]
TRIPLE_PROG[40:48] = [STORE, 110, ADD, 110, ADD, 110, RET, 0]"""),
    ("run", """cpu = StackCPU(TRIPLE_PROG).run()
assert cpu.halted and cpu.mem[100] == 15 and cpu.mem[101] == 21
assert cpu.sp == 256 and cpu.max_depth == 1
print('통과')"""),
    ("sol", """서브루틴은 반환 주소 한 칸만 쌓으므로 최대 깊이가 1이고, 끝나면 SP가 256으로 돌아온다. 두 호출이 같은 RET으로 각각 4번지와 10번지로 돌아간다."""),
    ("md", """## 4. 프레임 오프셋 읽기

`gcc -S` 출력의 `-24(%rbp)` 같은 표기를 실제 주소로 바꾼다. `operand_addr("-24(%rbp)", {"rbp": 0x7ffd1000})`는 `0x7ffd1000 - 24`를 돌려준다. 오프셋이 없는 `(%rsp)`는 0으로 본다. 레지스터 이름은 `%` 뒤의 글자다.

<details><summary>힌트</summary>

`re.fullmatch(r"(-?\\d*)\\(%(\\w+)\\)", text)`로 오프셋과 이름을 나눈다.

</details>"""),
    ("todo", """import re


def operand_addr(text, regs):
    return ...""", """import re


def operand_addr(text, regs):
    m = re.fullmatch(r"(-?\\d*)\\(%(\\w+)\\)", text)
    offset = int(m.group(1)) if m.group(1) not in ("", "-") else 0
    return regs[m.group(2)] + offset"""),
    ("run", """regs = {"rbp": 0x7FFD1000, "rsp": 0x7FFD0FF0}
assert operand_addr("-24(%rbp)", regs) == 0x7FFD1000 - 24
assert operand_addr("8(%rbp)", regs) == 0x7FFD1008
assert operand_addr("(%rsp)", regs) == 0x7FFD0FF0
assert operand_addr("-8(%rsp)", regs) == 0x7FFD0FE8
print('통과')"""),
    ("sol", """`8(%rbp)`는 프롤로그를 마친 뒤 반환 주소가 있는 곳이고 `-24(%rbp)`는 add3의 첫 인수 a를 저장한 곳이다. 같은 칸을 `%rsp` 기준으로 적을 수도 있으므로 표기만 보고 칸을 정하지 말고 그 순간 레지스터 값을 함께 본다."""),
    ("md", """## 5. 안전한 복사

7-7절 모형의 `bytearray` 프레임에 `data`를 0번 바이트부터 복사하되, 버퍼 크기 `size`를 넘지 않게 한다. 최대 `size - 1`바이트를 쓰고 그 뒤에 널 바이트를 둔다. 돌려주는 값은 `snprintf`처럼 제한이 없었다면 썼을 길이 `len(data)`다.

<details><summary>힌트</summary>

`n = min(len(data), size - 1)`만큼 쓴 뒤 `frame[n] = 0`.

</details>"""),
    ("todo", """def safe_copy(frame, data, size):
    ...""", """def safe_copy(frame, data, size):
    n = min(len(data), size - 1)
    frame[:n] = data[:n]
    frame[n] = 0
    return len(data)"""),
    ("run", """RET_ADDR = 0x401136
f = bytearray(24)
f[16:24] = RET_ADDR.to_bytes(8, "little")
need = safe_copy(f, b"A" * 16 + b"\\x99\\x10\\x40", 8)
assert need == 19 and f[:8] == b"AAAAAAA\\0"
assert int.from_bytes(f[16:24], "little") == RET_ADDR and f[8:16] == bytes(8)
g = bytearray(24)
assert safe_copy(g, b"kim", 8) == 3 and g[:4] == b"kim\\0"
print('통과')"""),
    ("sol", """돌려준 19가 8 이상이므로 잘렸다는 것을 호출자가 안다. 버퍼 밖(8번 바이트부터)은 그대로이고 반환 주소도 바뀌지 않았다. 잘린 이름을 쓸지 거부할지는 프로그램이 정한다."""),
    ("md", """## 정리

반환 주소는 부른 곳마다 달라서 명령에 박아 둘 수 없고, 스택에 넣었다가 꺼낸다. 프레임에는 반환 주소와 지켜야 할 값, 지역 변수가 함께 있다. 그래서 지역 버퍼의 경계를 지키는 일이 실행 흐름을 지키는 일이 된다. 9장에서는 이 CPU에 인터럽트를 더한다."""),
]
