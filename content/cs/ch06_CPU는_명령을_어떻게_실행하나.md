---
title: CPU는 명령을 어떻게 실행하나
description: 누산기 하나와 명령 8개로 된 가상 CPU를 Python으로 만들고, 페치-디코드-실행과 분기, 파이프라인을 실행 추적으로 확인한다.
chapter: 6
order: 6
minutes:
  read: 45
  practice: 50
prerequisites: [0, 1, 2, 3, 4, 5]
objectives:
  - text: "프로그램과 데이터가 같은 메모리에 수로 들어 있음을 설명하고, 기계어를 명령으로 풀어 읽는다"
    check: quiz
  - text: "가상 CPU의 레지스터와 명령 8개로 페치-디코드-실행을 한 단계씩 추적한다"
    check: quiz
  - text: "조건 분기와 무조건 분기로 반복을 만들고 실행 결과를 예측한다"
    check: quiz
  - text: "파이프라인이 처리량을 높이는 원리와 분기가 만드는 손실을 계산한다"
    check: quiz
  - text: "실습 노트북 06을 끝낸다"
    check: notebook
---

메모리에 수 여덟 개 `2 100 4 101 3 102 0 0`이 들어 있다. 100번지에는 7, 101번지에는 5가 있다. CPU가 0번지부터 이 수들을 읽어 나가면 102번지에는 무엇이 남을까? 답을 먼저 적어 두자. 이 여덟 개의 수는 사실 프로그램이고, 6-4절에서 실행해 답을 확인한다. 이 장에서는 이런 수를 읽고 실행하는 작은 CPU를 직접 만든다. [4장](/cs/ch04/)의 가산기와 멀티플렉서가 계산을 하고, [5장](/cs/ch05/)의 레지스터가 값을 기억한다는 것을 배웠다. 이번에는 그 부품이 하는 일을 묶은 모형으로 "다음에 무엇을 할지"를 메모리에서 읽어 오는 기계를 본다. 여기서 만든 가상 CPU는 7장(함수 호출), 9장(인터럽트), 24장(작은 컴퓨터 만들기)이 그대로 이어 쓴다. 읽기 45분, 실습 50분을 잡는다.

![메모리에서 PC가 가리키는 두 칸을 IR과 인수로 읽어 오는 페치, 명령 번호로 할 일을 고르는 디코드, 누산기와 메모리를 바꾸는 실행이 고리를 이루고, 분기 명령은 PC를 새 주소로 바꾼다](/figures/cs/ch06_instruction_cycle.svg)

**그림 설명.** 가상 CPU의 명령 주기를 그린 그림이다. 왼쪽은 메모리 256칸이고 오른쪽은 CPU 안의 레지스터 넷(PC, IR, 인수, 누산기)이다. ① 페치는 PC가 가리키는 두 칸을 IR과 인수로 읽고 PC에 2를 더한다. ② 디코드는 IR의 명령 번호로 할 일을 고른다. ③ 실행은 누산기나 메모리를 바꾸고, 분기 명령이면 PC를 새 주소로 바꾼다. 이 고리를 HALT를 만날 때까지 되풀이한다(6-3·6-4절). 분기가 PC를 바꾸는 경로는 6-5절에서 다룬다.

## 6-1. 이 장의 목표

| 목표 | 완료 기준 |
|---|---|
| 프로그램과 데이터가 같은 메모리에 수로 들어 있음을 설명하고, 기계어를 명령으로 풀어 읽는다 | 수 목록을 명령과 피연산자로 풀어 읽는다 |
| 가상 CPU의 레지스터와 명령 8개로 페치-디코드-실행을 한 단계씩 추적한다 | 명령마다 PC와 누산기 값이 어떻게 바뀌는지 표로 적는다 |
| 조건 분기와 무조건 분기로 반복을 만들고 실행 결과를 예측한다 | JZ와 JMP로 만든 반복의 실행 횟수와 결과를 예측한다 |
| 파이프라인이 처리량을 높이는 원리와 분기가 만드는 손실을 계산한다 | 단계 수와 명령 수로 걸리는 주기를 구하고, 분기 손실을 더한다 |
| 실습 노트북 06을 끝낸다 | 모든 점검 셀이 `통과`를 출력한다 |

## 6-2. 프로그램도 메모리 안의 수다

CPU가 실행하는 명령은 모두 수로 적혀 있다. CPU가 직접 읽는 이 수의 나열을 **기계어**(machine code)라고 한다. 어떤 수가 어떤 명령을 뜻하는지 정한 약속을 **명령어 집합**(instruction set)이라고 한다. CPU 회사는 명령어 집합을 설명서로 공개한다. 예를 들어 Intel은 x86-64 명령어 집합 설명서를 내려받을 수 있게 둔다(6-10절 링크).

이 장의 가상 CPU는 명령어 집합이 아주 작다. 명령 하나는 메모리 두 칸을 차지한다. 첫 칸은 무엇을 할지 정하는 **연산 코드**(opcode)이고, 둘째 칸은 그 명령이 쓸 값이나 주소인 **피연산자**(operand)다. 연산 코드는 0부터 7까지 여덟 개다.

| 연산 코드 | 이름 | 하는 일 |
|---:|---|---|
| 0 | `HALT` | 멈춘다(피연산자는 쓰지 않는다) |
| 1 | `LOADI n` | 누산기 ← n |
| 2 | `LOAD a` | 누산기 ← 메모리[a] |
| 3 | `STORE a` | 메모리[a] ← 누산기 |
| 4 | `ADD a` | 누산기 ← (누산기 + 메모리[a]) mod 256 |
| 5 | `SUB a` | 누산기 ← (누산기 − 메모리[a]) mod 256 |
| 6 | `JMP a` | PC ← a |
| 7 | `JZ a` | 누산기가 0이면 PC ← a |

`HALT`, `LOAD`처럼 사람이 읽기 쉽게 붙인 이름을 **니모닉**(mnemonic)이라고 한다. 니모닉으로 적은 프로그램을 **어셈블리어**(assembly language)라고 한다. 메모리 한 칸에는 0부터 255까지 담긴다. 덧셈과 뺄셈이 256으로 나눈 나머지를 남기는 것은 [2장](/cs/ch02/)의 8비트 부호 없는 정수와 같다.

도입부의 수 여덟 개를 표에 맞춰 풀어 보자. 두 칸씩 끊어 첫 칸을 이름으로 바꾸면 된다.

```python
HALT, LOADI, LOAD, STORE, ADD, SUB, JMP, JZ = range(8)
OPNAMES = {HALT: "HALT", LOADI: "LOADI", LOAD: "LOAD", STORE: "STORE",
           ADD: "ADD", SUB: "SUB", JMP: "JMP", JZ: "JZ"}


def disasm(mem, start, end):
    for addr in range(start, end, 2):
        op, arg = mem[addr], mem[addr + 1]
        print(f"{addr:3}  {op:3} {arg:3}   {OPNAMES.get(op, '?'):<5} {arg}")


disasm([2, 100, 4, 101, 3, 102, 0, 0], 0, 8)
```

```output
  0    2 100   LOAD  100
  2    4 101   ADD   101
  4    3 102   STORE 102
  6    0   0   HALT  0
```

이렇게 기계어를 니모닉으로 되돌리는 일을 역어셈블(disassemble)이라고 한다. 같은 수 2가 0번지에서는 연산 코드(`LOAD`)이고, 다른 프로그램의 데이터 칸에서는 그냥 값 2일 수 있다. 수 자체에는 명령인지 데이터인지 표시가 없다. CPU가 PC로 가리켜 읽으면 명령이 되고, `LOAD`로 읽으면 데이터가 된다.

::quiz{id="ch06-i01"}

## 6-3. 가상 CPU의 부품: 레지스터와 메모리

가상 CPU 안에는 [5장](/cs/ch05/)의 레지스터 역할을 하는 값이 넷 있다. 이 모형은 레지스터를 Python 속성으로, 가산기를 `% 256` 연산으로 줄였다.

| 레지스터 | 속성 이름 | 담는 것 |
|---|---|---|
| **프로그램 카운터**(program counter, PC) | `pc` | 다음에 읽을 명령의 주소 |
| **명령 레지스터**(instruction register, IR) | `ir` | 방금 읽은 연산 코드 |
| 인수 레지스터 | `arg` | 방금 읽은 피연산자 |
| **누산기**(accumulator) | `acc` | 계산 중인 값 하나 |

누산기는 계산 결과를 모아 두는 레지스터다. 이 CPU의 `ADD`와 `SUB`는 늘 누산기와 메모리 한 칸을 계산해 누산기에 되돌려 놓는다. 그래서 명령에 피연산자를 하나만 적어도 된다.

아래 `TinyCPU` 클래스가 이 장의 가상 CPU 전부다. 7장과 9장도 이 클래스를 그대로 가져와 명령을 덧붙인다. 메서드는 넷이다. `fetch()`는 명령을 읽고, `execute()`는 연산 코드에 따라 할 일을 고르고(디코드) 실행한다. `step()`은 이 둘을 한 번 돌린다. `run()`은 `HALT`를 만나거나 `limit` 단계에 이를 때까지 `step()`을 되풀이한다.

```python
class TinyCPU:
    """누산기 하나, 메모리 256칸(칸마다 0~255), 명령 하나는 [연산 코드, 피연산자] 두 칸."""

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


cpu = TinyCPU([2, 100, 4, 101, 3, 102, 0, 0])
print(cpu.pc, cpu.acc, cpu.mem[:8], len(cpu.mem))
```

```output
0 0 [2, 100, 4, 101, 3, 102, 0, 0] 256
```

만든 직후의 CPU는 PC와 누산기가 0이고, 메모리 앞쪽 여덟 칸에 프로그램이 들어 있다. 나머지 248칸은 0이다. 0은 `HALT`의 연산 코드이므로 PC가 프로그램 밖으로 나가면 곧 멈춘다. 연산 코드가 0~7 밖이면 `execute()`가 `ValueError`를 낸다. 이 오류는 9장에서 CPU가 운영체제에 알리는 예외(→9장)로 바꾼다.

::quiz{id="ch06-i02"}

## 6-4. 페치-디코드-실행 한 바퀴

명령 하나를 처리하는 세 단계는 다음과 같다.

1. **페치**(fetch): PC가 가리키는 두 칸을 IR과 인수 레지스터로 읽고, PC에 2를 더한다.
2. **디코드**(decode): IR의 연산 코드를 보고 할 일을 고른다. `execute()`의 `if`·`elif` 사슬이 이 일을 한다.
3. **실행**(execute): 누산기나 메모리, PC를 바꾼다.

이 세 단계의 되풀이를 **명령 주기**(instruction cycle)라고 한다. PC는 페치 단계에서 이미 다음 명령을 가리킨다는 점을 기억하자. 실행 단계가 PC를 건드리지 않으면 다음 명령은 바로 뒤 두 칸이다.

예측해 보자. 100번지에 7, 101번지에 5를 넣고 실행하면 각 명령 뒤 누산기는 몇일까?

```python
cpu = TinyCPU([LOAD, 100, ADD, 101, STORE, 102, HALT, 0])
cpu.mem[100], cpu.mem[101] = 7, 5
cpu.run(trace=True)
print("102번지:", cpu.mem[102], "단계:", cpu.steps)
```

```output
  0 LOAD  100 | acc=  7 pc=  2
  2 ADD   101 | acc= 12 pc=  4
  4 STORE 102 | acc= 12 pc=  6
  6 HALT    0 | acc= 12 pc=  8
102번지: 12 단계: 4
```

한 줄이 명령 주기 한 바퀴다. 맨 앞 수는 그 명령을 읽은 주소이고, `pc=`는 실행이 끝난 뒤의 PC다. `STORE`는 누산기를 바꾸지 않고 메모리만 바꾼다. 그래서 누산기는 그대로 12다. `HALT`도 PC를 8로 올린 뒤에 멈춘다. 페치가 먼저 일어나기 때문이다.

이번에는 프로그램의 피연산자 하나를 바꿔 보자. `STORE 102`를 `STORE 5`로 바꾸면 무슨 일이 생길까?

```python
cpu = TinyCPU([LOAD, 100, ADD, 101, STORE, 5, HALT, 0])
cpu.mem[100], cpu.mem[101] = 7, 5
cpu.run(trace=True)
print(cpu.mem[:8])
```

```output
  0 LOAD  100 | acc=  7 pc=  2
  2 ADD   101 | acc= 12 pc=  4
  4 STORE   5 | acc= 12 pc=  6
  6 HALT    0 | acc= 12 pc=  8
[2, 100, 4, 101, 3, 12, 0, 0]
```

5번지는 `STORE` 명령 자신의 피연산자 칸이다. 프로그램이 자기 몸을 덮어썼다. 이번에는 이미 실행이 끝난 칸이라 실행 흐름은 같다. 다만 결과 12는 102번지가 아니라 5번지에 남았다. 그러나 앞으로 실행할 칸을 덮어쓰면 프로그램이 달라진다. 프로그램과 데이터가 같은 메모리에 있기 때문에 생기는 일이다. 9장에서는 운영체제가 이런 실수를 막기 위해 메모리를 나눠 지키는 방법(→9장)을 본다.

::quiz{id="ch06-i03"}

## 6-5. 분기: 조건과 반복

지금까지는 PC가 2씩 늘기만 했다. 실행 단계가 PC에 새 주소를 넣으면 다음 명령이 그 주소에서 나온다. 이를 **분기**(branch)라고 한다. `JMP`는 늘 분기하고, `JZ`는 누산기가 0일 때만 분기하는 **조건 분기**(conditional branch)다. 둘을 섞으면 반복을 만들 수 있다.

100번지의 n부터 1까지 더해 101번지에 남기는 프로그램을 보자. 102번지에는 1을 넣어 두고 n에서 뺀다. 주석에 각 명령의 주소를 적었다.

```python
SUM_PROGRAM = [
    LOADI, 1,      #  0: acc = 1
    STORE, 102,    #  2: 102번지 = 1 (빼는 값)
    LOADI, 0,      #  4: acc = 0
    STORE, 101,    #  6: 합 = 0
    LOAD, 100,     #  8: 반복 시작: acc = n
    JZ, 24,        # 10: n이 0이면 24번지로
    ADD, 101,      # 12: acc = n + 합
    STORE, 101,    # 14: 합 = acc
    LOAD, 100,     # 16: acc = n
    SUB, 102,      # 18: acc = n - 1
    STORE, 100,    # 20: n = acc
    JMP, 8,        # 22: 반복 시작으로
    HALT, 0,       # 24: 끝
]


def run_sum(n):
    cpu = TinyCPU(SUM_PROGRAM)
    cpu.mem[100] = n
    cpu.run()
    return cpu.mem[101], cpu.steps


print(run_sum(5))
print(run_sum(0))
```

```output
(15, 47)
(0, 7)
```

n이 5면 합 15에 47단계가 걸렸다. 단계 수를 계산해 맞춰 보자. 처음 준비 명령이 4개다. 반복 한 바퀴는 8번지부터 22번지까지 명령 8개이고 5바퀴를 돈다. 마지막에 n이 0이 되면 `LOAD`, `JZ`, `HALT` 3개를 실행한다. 4 + 8 × 5 + 3 = 47이다. n이 0이면 반복을 한 번도 돌지 않고 4 + 3 = 7단계로 끝난다.

예측해 보자. n이 30이면 합은 1부터 30까지의 합 465일까?

```python
print(run_sum(30))
print(465 % 256)
```

```output
(209, 247)
209
```

한 칸에는 255까지만 담기므로 합은 465를 256으로 나눈 나머지 209가 된다. CPU는 넘친 것을 알리지 않는다. [2장](/cs/ch02/)의 오버플로가 기계어 수준에서 그대로 일어난다.

반복을 만들 때 자주 하는 실수는 `JMP`의 목적지를 틀리는 것이다. 23번지의 피연산자 8을 10이나 12로 바꿔 보자.

```python
for target in (10, 12):
    cpu = TinyCPU(SUM_PROGRAM)
    cpu.mem[23] = target
    cpu.mem[100] = 5
    cpu.run()
    print(target, cpu.halted, cpu.steps, cpu.mem[101])
```

```output
10 True 42 15
12 False 1000 191
```

`JMP 10`은 n을 다시 읽지 않고 `JZ`로 간다. 이때 누산기에는 방금 `STORE`한 n−1이 남아 있다. 그래서 우연히 맞는 답을 내고 단계만 5개 줄었다. `JMP 12`는 `JZ` 검사를 건너뛴다. n이 0을 지나 255로 돌아가도 멈출 곳이 없다. `run()`의 `limit`가 이 무한 반복을 1000단계에서 끊었고, 그때 합 칸에 남은 191은 의미 없는 값이다. 실제 컴퓨터에서 끝나지 않는 프로그램을 누가 멈추는지는 9장의 타이머 인터럽트(→9장)에서 다룬다.

::quiz{id="ch06-i04"}
::quiz{id="ch06-i05"}

## 6-6. 명령을 하나 더하기

계산 결과를 화면에 보이려면 출력 명령이 필요하다. `TinyCPU`를 상속하고 `execute()`에 새 연산 코드를 하나 더해 보자. 8번 `OUT`은 누산기 값을 출력 장치에 보낸다. 여기서 출력 장치는 리스트 `out`이다.

```python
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


countdown = [
    LOADI, 1, STORE, 102,   # 0, 2: 102번지 = 1
    LOADI, 3,               # 4: acc = 3
    OUT, 0,                 # 6: 반복 시작: 출력
    SUB, 102,               # 8: acc = acc - 1
    JZ, 14,                 # 10: 0이면 끝으로
    JMP, 6,                 # 12
    HALT, 0,                # 14
]
cpu = OutCPU(countdown).run()
print(cpu.out, cpu.steps)
```

```output
[3, 2, 1] 15
```

새 명령은 먼저 확인하고, 아니면 `super().execute()`로 원래 여덟 명령에 넘긴다. 이 모양이 이 과목의 약속이다. 7장은 같은 방식으로 9~12번(`CALL`, `RET`, `PUSH`, `POP`)을, 9장은 13~14번(`SYSCALL`, `IRET`)을 더한다. 연산 코드 번호가 장마다 겹치지 않도록 미리 정해 둔 것이다. 하드웨어로 치면 명령을 더하는 일은 디코드 회로에 갈래를 하나 늘리고, 실행에 쓸 데이터 경로를 잇는 일이다.

::quiz{id="ch06-i06"}

## 6-7. 파이프라인: 명령을 겹쳐 실행하기

이 절의 주기는 [5장](/cs/ch05/)의 클록이 한 번 0과 1을 오가는 시간, 곧 **클록 주기**(clock cycle)다. 6-4절의 명령 주기와는 다른 말이다. 지금까지는 명령 하나의 세 단계를 다 끝낸 뒤 다음 명령을 시작했다. 각 단계가 한 클록 주기씩 걸린다면 명령 n개에 3n주기가 든다. 그런데 페치를 맡은 회로는 첫 명령을 디코드하는 동안 놀고 있다. 그동안 다음 명령을 미리 읽어 두면 어떨까? 단계마다 다른 명령을 맡겨 겹쳐 실행하는 방식을 **파이프라인**(pipeline)이라고 한다.

```python
def pipeline_chart(names, stages="FDE"):
    k, n = len(stages), len(names)
    cycles = k + n - 1
    print("주기    " + " ".join(f"{c:>2}" for c in range(1, cycles + 1)))
    for i, name in enumerate(names):
        row = ["  "] * cycles
        for s, letter in enumerate(stages):
            row[i + s] = f"{letter:>2}"
        print(f"{name:<7} " + " ".join(row).rstrip())
    return cycles


print(pipeline_chart(["LOAD", "ADD", "STORE", "HALT"]))
```

```output
주기     1  2  3  4  5  6
LOAD     F  D  E
ADD         F  D  E
STORE          F  D  E
HALT              F  D  E
6
```

F, D, E는 페치, 디코드, 실행이다. 3주기째에는 세 명령이 동시에 서로 다른 단계에 있다. 첫 명령이 끝나는 데는 여전히 3주기가 걸리지만, 그 뒤로는 주기마다 명령 하나가 끝난다. 단계가 k개이고 명령이 n개면 k + n − 1주기가 든다. 명령 하나가 걸리는 시간은 줄지 않았다. 단위 시간에 끝내는 명령 수, 곧 **처리량**(throughput)이 늘었다.

분기는 이 겹침을 깨뜨린다. 이 모형에서는 `JMP`가 실행 단계에서 PC를 바꾼다. 그때 이미 바로 뒤 두 명령을 페치·디코드하고 있었다. 분기하면 그 두 명령은 버려야 한다. 이처럼 다음에 실행할 명령을 늦게 알아서 생기는 문제를 **제어 해저드**(control hazard)라고 한다. 이 모형에서 분기가 실제로 일어날 때마다 k − 1 = 2주기를 잃는다.

6-5절의 합 프로그램(n=5)에서 분기가 몇 번 일어났는지 세어 손실을 구해 보자. 명령을 읽은 주소 바로 뒤가 아닌 곳으로 PC가 갔으면 분기가 일어난 것이다.

```python
def count_taken(cpu, limit=1000):
    taken = 0
    while not cpu.halted and cpu.steps < limit:
        here = cpu.step()
        if not cpu.halted and cpu.pc != here + 2:
            taken += 1
    return taken


cpu = TinyCPU(SUM_PROGRAM)
cpu.mem[100] = 5
taken = count_taken(cpu)
n, k = cpu.steps, 3
print("명령", n, "분기", taken)
print("겹치지 않으면", k * n)
print("이상적 파이프라인", k + n - 1)
print("분기 손실 포함", k + n - 1 + (k - 1) * taken)
```

```output
명령 47 분기 6
겹치지 않으면 141
이상적 파이프라인 49
분기 손실 포함 61
```

분기는 `JMP 8` 다섯 번과 마지막 `JZ 24` 한 번이다. `JZ`가 분기하지 않은 다섯 번은 손실이 없다. 겹치지 않으면 141주기, 손실까지 넣은 파이프라인은 61주기다. 반복이 많은 프로그램일수록 분기 손실의 비중이 커진다. 이 장의 파이프라인은 세 단계짜리 모형이다. 실제 CPU의 단계 수와 분기 처리 방식은 설계마다 다르며 이 과목에서 다루지 않는다.

::quiz{id="ch06-i07"}

## 6-8. 실제 CPU와 같은 점, 다른 점

가상 CPU는 실제 CPU를 아주 작게 줄인 모형이다. 같은 점과 다른 점을 나눠 두자.

| 항목 | 가상 CPU | 실제 x86-64 CPU에서 확인할 곳 |
|---|---|---|
| 명령 주기 | 페치-디코드-실행을 되풀이한다 | 6-10절의 버몬트 대학 강의 자료는 같은 고리를 PC와 IR로 설명한다 |
| 레지스터 | PC, IR, 인수, 누산기 | 7장의 `gcc -S` 출력에 `%rax`, `%rbp`, `%rsp` 같은 여러 레지스터가 나온다(→7장) |
| 명령 길이 | 늘 두 칸 | 7장의 `objdump` 출력에서 명령마다 바이트 수가 다르다(→7장) |
| 보호 | 어떤 명령이든 실행한다 | 9장의 사용자 모드와 커널 모드(→9장) |

버몬트 대학 강의 자료는 파이프라인, 비순차 실행(out-of-order execution), 캐시(→8장)가 모두 같은 명령 주기 위에 쌓인 기술이라고 설명한다.

::quiz{id="ch06-i08"}

## 6-9. 실습과 문제

[문제 노트북](/notebooks/cs/문제/ch06_CPU는_명령을_어떻게_실행하나.ipynb)에서 빈칸을 채우고 점검 셀을 실행한다. 막히면 [해설 노트북](/notebooks/cs/해설/ch06_CPU는_명령을_어떻게_실행하나.ipynb)과 비교한다. Python 3.12 표준 라이브러리만 쓴다.

| 번호 | 과제 | 확인할 점 |
|---|---|---|
| 1 | 역어셈블 | 두 칸씩 끊어 읽었는가 |
| 2 | 뺄셈 프로그램 쓰기 | 결과를 쓸 주소와 읽을 주소를 섞지 않았는가 |
| 3 | 곱셈을 덧셈 반복으로 | 반복 횟수를 세는 칸을 따로 두었는가 |
| 4 | `JNZ` 명령 더하기 | 새 명령을 먼저 검사하고 나머지는 `super()`에 넘겼는가 |
| 5 | 분기 횟수와 파이프라인 주기 | 분기하지 않은 `JZ`를 손실에서 뺐는가 |

## 6-10. 공식 문서와 참고 자료

- Intel, Intel 64 and IA-32 Architectures Software Developer's Manuals: <https://www.intel.com/content/www/us/en/developer/articles/technical/intel-sdm.html>
- Clayton Cafiero(University of Vermont), Fetch, decode, execute (repeat!): <https://www.uvm.edu/~cbcafier/cs2210/content/02_basics_of_architecture/fetch_decode_execute.html>
- Nisan & Schocken, Nand to Tetris Project 5: Computer Architecture: <https://www.nand2tetris.org/project05>
- 가상 CPU의 명령어 집합과 파이프라인 모형은 이 과목에서 정한 교육용 모형이다. 위 실행 결과가 근거다.
