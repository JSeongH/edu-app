CELLS = [
    ("md", """# 6장 실습 · 가상 CPU 다루기

6장의 가상 CPU(`TinyCPU`)로 기계어를 읽고, 프로그램을 쓰고, 명령을 하나 더한다. 빈칸 `...`을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 다시 실행해 본다. Python 3.12 표준 라이브러리만 쓴다."""),
    ("run", """HALT, LOADI, LOAD, STORE, ADD, SUB, JMP, JZ = range(8)
OPNAMES = {HALT: "HALT", LOADI: "LOADI", LOAD: "LOAD", STORE: "STORE",
           ADD: "ADD", SUB: "SUB", JMP: "JMP", JZ: "JZ"}


class TinyCPU:
    \"\"\"누산기 하나, 메모리 256칸(칸마다 0~255), 명령 하나는 [연산 코드, 피연산자] 두 칸.\"\"\"

    def __init__(self, program, size=256):
        self.mem = [0] * size
        self.mem[:len(program)] = program
        self.pc = 0
        self.acc = 0
        self.ir = 0
        self.arg = 0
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


cpu = TinyCPU([LOAD, 100, ADD, 101, STORE, 102, HALT, 0])
cpu.mem[100], cpu.mem[101] = 7, 5
cpu.run(trace=True)
print("준비 완료:", cpu.mem[102])"""),
    ("md", """## 1. 역어셈블

메모리 리스트 `mem`의 `start`번지부터 `end`번지 앞까지 두 칸씩 끊어 `"LOAD 100"` 꼴의 문자열 목록을 돌려준다. 이름을 모르는 연산 코드는 `"?9 0"`처럼 물음표 뒤에 번호를 붙인다.

<details><summary>힌트</summary>

`range(start, end, 2)`로 주소를 돌고 `OPNAMES.get(op, f"?{op}")`를 쓴다.

</details>"""),
    ("todo", """def disasm_list(mem, start, end):
    return ...""", """def disasm_list(mem, start, end):
    return [f"{OPNAMES.get(mem[a], f'?{mem[a]}')} {mem[a + 1]}" for a in range(start, end, 2)]"""),
    ("run", """assert disasm_list([2, 100, 4, 101, 3, 102, 0, 0], 0, 8) == ["LOAD 100", "ADD 101", "STORE 102", "HALT 0"]
assert disasm_list([9, 0, 1, 7], 0, 4) == ["?9 0", "LOADI 7"]
print('통과')"""),
    ("sol", """두 칸 가운데 첫 칸이 연산 코드, 둘째 칸이 피연산자다. 수 자체에는 명령이라는 표시가 없으므로 어디서부터 끊느냐가 중요하다. 1번지부터 끊으면 같은 메모리가 전혀 다른 명령으로 읽힌다."""),
    ("md", """## 2. 뺄셈 프로그램

102번지에 (100번지 값 − 101번지 값)을 남기고 멈추는 기계어 리스트 `SUB_PROG`를 쓴다. 0번지부터 시작한다. 뺄셈 결과는 가상 CPU 규칙대로 256으로 나눈 나머지다.

<details><summary>힌트</summary>

6-4절의 덧셈 프로그램에서 명령 하나만 바꾸면 된다.

</details>"""),
    ("todo", """SUB_PROG = [...]""", """SUB_PROG = [LOAD, 100, SUB, 101, STORE, 102, HALT, 0]"""),
    ("run", """def run_sub(x, y):
    c = TinyCPU(SUB_PROG)
    c.mem[100], c.mem[101] = x, y
    c.run()
    assert c.halted, "HALT로 끝나지 않았다"
    return c.mem[102]


assert run_sub(9, 4) == 5 and run_sub(4, 9) == 251 and run_sub(0, 0) == 0
print('통과')"""),
    ("sol", """`ADD 101`을 `SUB 101`로 바꾼다. 4 − 9는 −5이고 256으로 나눈 나머지는 251이다. 2장의 8비트 2의 보수로 읽으면 251은 −5다."""),
    ("md", """## 3. 곱셈을 덧셈 반복으로

가상 CPU에는 곱셈 명령이 없다. 102번지에 (100번지 값 × 101번지 값) mod 256을 남기는 프로그램 `MUL_PROG`를 쓴다. 101번지는 반복 횟수로 써서 망가져도 된다. 103번지에는 상수 1을 직접 넣어 두고 쓴다.

<details><summary>힌트</summary>

6-5절 합 프로그램과 같은 모양이다. 반복마다 102번지에 100번지 값을 더하고, 101번지를 1 줄이고, 101번지가 0이면 끝낸다.

</details>"""),
    ("todo", """MUL_PROG = [...]""", """MUL_PROG = [
    LOADI, 1, STORE, 103,     # 0, 2: 103번지 = 1
    LOADI, 0, STORE, 102,     # 4, 6: 곱 = 0
    LOAD, 101,                # 8: 반복 시작
    JZ, 26,                   # 10
    LOAD, 102, ADD, 100, STORE, 102,   # 12, 14, 16
    LOAD, 101, SUB, 103, STORE, 101,   # 18, 20, 22
    JMP, 8,                   # 24
    HALT, 0,                  # 26
]"""),
    ("run", """def run_mul(x, y):
    c = TinyCPU(MUL_PROG)
    c.mem[100], c.mem[101] = x, y
    c.run(limit=5000)
    assert c.halted, "HALT로 끝나지 않았다"
    return c.mem[102]


assert run_mul(6, 7) == 42 and run_mul(5, 0) == 0 and run_mul(0, 9) == 0 and run_mul(20, 13) == 4
print('통과')"""),
    ("sol", """반복 횟수 칸(101번지)을 먼저 검사해야 0을 곱할 때 바로 끝난다. 20 × 13 = 260은 한 칸을 넘으므로 256으로 나눈 나머지 4가 남는다. 6-5절처럼 단계 수를 세어 보면 곱하는 수만큼 반복이 돈다."""),
    ("md", """## 4. `JNZ` 명령 더하기

`TinyCPU`를 상속해 `JnzCPU`를 만든다. 실습용 연산 코드 20번 `JNZ a`는 누산기가 0이 **아니면** PC를 a로 바꾼다. 6-6절의 `OutCPU`처럼 새 명령을 먼저 검사하고 나머지는 부모에게 넘긴다.

<details><summary>힌트</summary>

`if self.ir == JNZ:` 안에서 `self.acc != 0`을 검사한다. `else:`에서 `super().execute()`를 부른다.

</details>"""),
    ("todo", """JNZ = 20
OPNAMES[JNZ] = "JNZ"


class JnzCPU(TinyCPU):
    def execute(self):
        ...""", """JNZ = 20
OPNAMES[JNZ] = "JNZ"


class JnzCPU(TinyCPU):
    def execute(self):
        if self.ir == JNZ:
            if self.acc != 0:
                self.pc = self.arg
        else:
            super().execute()"""),
    ("run", """# 100번지 값을 0이 될 때까지 1씩 줄이며 줄인 횟수를 101번지에 센다
prog = [LOADI, 1, STORE, 102,
        LOAD, 100, JZ, 26,
        SUB, 102, STORE, 100,
        LOAD, 101, ADD, 102, STORE, 101,
        LOAD, 100, JNZ, 8,
        HALT, 0, HALT, 0, HALT, 0]
c = JnzCPU(prog)
c.mem[100] = 4
c.run()
assert c.halted and c.mem[101] == 4 and c.mem[100] == 0
c = JnzCPU(prog)
c.run()
assert c.halted and c.mem[101] == 0
assert JnzCPU([LOADI, 5, JZ, 6, HALT, 0, LOADI, 9, HALT, 0]).run().acc == 5
print('통과')"""),
    ("sol", """`JNZ`는 `JZ`의 조건만 뒤집은 것이다. 반복 끝에 `JNZ`를 두면 "아직 0이 아니면 다시"를 명령 하나로 쓸 수 있어, `JZ`와 `JMP` 두 개로 만든 반복보다 반복마다 명령이 하나 적다. 마지막 점검은 원래 명령(`JZ`)이 부모 클래스에서 그대로 동작하는지 본다."""),
    ("md", """## 5. 분기 횟수와 파이프라인 주기

CPU를 끝까지 실행하며 `(실행한 명령 수, 실제로 일어난 분기 수, 주기 수)`를 돌려주는 `pipeline_cost(cpu, k)`를 쓴다. 주기 수는 6-7절 모형대로 k + n − 1에 분기마다 k − 1을 더한다. 분기는 명령을 읽은 주소 바로 뒤(here + 2)가 아닌 곳으로 PC가 간 경우다.

<details><summary>힌트</summary>

`here = cpu.step()`으로 읽은 주소를 받는다. `HALT`를 실행한 단계는 분기로 세지 않는다.

</details>"""),
    ("todo", """def pipeline_cost(cpu, k=3, limit=1000):
    ...""", """def pipeline_cost(cpu, k=3, limit=1000):
    taken = 0
    while not cpu.halted and cpu.steps < limit:
        here = cpu.step()
        if not cpu.halted and cpu.pc != here + 2:
            taken += 1
    n = cpu.steps
    return n, taken, k + n - 1 + (k - 1) * taken"""),
    ("run", """SUM_PROGRAM = [LOADI, 1, STORE, 102, LOADI, 0, STORE, 101,
               LOAD, 100, JZ, 24, ADD, 101, STORE, 101,
               LOAD, 100, SUB, 102, STORE, 100, JMP, 8, HALT, 0]
c = TinyCPU(SUM_PROGRAM); c.mem[100] = 5
assert pipeline_cost(c) == (47, 6, 61)
c = TinyCPU(SUM_PROGRAM); c.mem[100] = 0
assert pipeline_cost(c, k=5) == (7, 1, 15)
print('통과')"""),
    ("sol", """n = 5이면 명령 47개, 분기 6번(JMP 다섯 번과 마지막 JZ 한 번)으로 3 + 47 − 1 + 2 × 6 = 61주기다. 단계가 5개인 모형에서는 분기 하나가 4주기를 잃는다. 단계를 늘리면 한 단계의 일이 작아지지만 분기 손실은 커진다는 점을 확인하자."""),
    ("md", """## 정리

오늘 만든 함수와 클래스를 다시 보자. 기계어는 수일 뿐이고, CPU는 PC가 가리키는 수를 읽고 고르고 실행하는 일을 되풀이한다. 7장에서는 이 CPU에 `CALL`과 `RET`을 더해 함수 호출을 만든다."""),
]
