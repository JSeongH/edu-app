CELLS = [
    ("md", """# 9장 실습 · 운영체제가 있는 가상 컴퓨터

9장의 `OsCPU`와 `boot()`로 모드, 트랩, 타이머, 시스템 콜을 다룬다. 빈칸 `...`을 채우고 바로 아래 점검 셀을 실행한다. strace와 `/proc` 실습은 원고 9-6·9-7절을 Linux나 WSL 터미널에서 따라 한다. 이 노트북은 Python 3.12 표준 라이브러리만 쓴다."""),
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


SYSCALL, IRET = 13, 14
OPNAMES.update({SYSCALL: "SYSCALL", IRET: "IRET"})
USER, KERNEL = "user", "kernel"
KERNEL_BASE = 192                       # 192~255번지는 커널 영역
VEC_TIMER, VEC_SYSCALL, VEC_FAULT = 252, 253, 254   # 트랩 표
CAUSE = 249                             # 트랩 원인 번호를 CPU가 적는 칸
PRIVILEGED = {HALT, OUT, IRET}


class Fault(Exception):
    \"\"\"사용자 모드에서 해서는 안 되는 일을 했다.\"\"\"


class OsCPU(OutCPU):
    def __init__(self, program, size=256, timer=0):
        super().__init__(program, size)
        self.mode = KERNEL              # 전원을 켜면 커널 모드
        self.epc, self.emode = 0, USER  # 트랩 때 저장한 PC와 모드
        self.timer = timer              # 사용자 모드 몇 단계마다 인터럽트를 걸지(0이면 끔)
        self.left = timer
        self.log = []                   # 관찰용: (단계, 무슨 트랩)

    def trap(self, vector, code, why):
        self.log.append((self.steps, why))
        self.epc, self.emode = self.pc, self.mode
        self.mode = KERNEL
        self.mem[CAUSE] = code
        self.pc = self.mem[vector]

    def execute(self):
        op, a = self.ir, self.arg
        if self.mode == USER:
            if op in PRIVILEGED:
                raise Fault(f"특권 명령 {OPNAMES[op]}")
            if op in (LOAD, STORE, ADD, SUB) and a >= KERNEL_BASE:
                raise Fault(f"보호된 주소 {a}")
        if op == SYSCALL:
            self.trap(VEC_SYSCALL, a, f"시스템 콜 {a}")
        elif op == IRET:
            self.pc, self.mode = self.epc, self.emode
        else:
            super().execute()

    def step(self):
        here, was_user = self.pc, self.mode == USER
        self.fetch()
        self.steps += 1
        try:
            self.execute()
        except (Fault, ValueError) as e:
            self.trap(VEC_FAULT, 1, f"예외: {e}")
        if self.timer and was_user and self.mode == USER:   # 사용자 명령 하나가 끝났다
            self.left -= 1
            if self.left == 0:
                self.left = self.timer
                self.trap(VEC_TIMER, 0, "타이머 인터럽트")
        return here


KERNEL_CODE = {
    192: [STORE, 248,     # 시스템 콜 처리기: 사용자 누산기를 맡긴다
          LOAD, CAUSE,    # 시스템 콜 번호
          JZ, 204,        # 0번(exit)이면 204로
          LOAD, 248,      # 1번(write): 맡긴 값을
          OUT, 0,         #   출력한다(커널 모드라 허용)
          IRET, 0,        #   사용자 프로그램으로 돌아간다
          HALT, 0],       # 204: exit
    206: [HALT, 0],       # 예외 처리기: 프로그램을 끝낸다
    208: [STORE, 248,     # 타이머 처리기
          LOAD, 247, ADD, 246, STORE, 247,   # 틱 수 += 1
          SUB, 245, JZ, 224,                 # 한도에 닿으면 224로
          LOAD, 248, IRET, 0,                # 아니면 돌아간다
          HALT, 0],                          # 224: 프로그램을 끝낸다
    226: [IRET, 0],       # 부팅 끝: 저장된 PC(0)와 모드(user)로 간다
}


def boot(user_program, timer=0, tick_limit=3):
    cpu = OsCPU(user_program, timer=timer)
    for addr, code in KERNEL_CODE.items():
        cpu.mem[addr:addr + len(code)] = code
    cpu.mem[245], cpu.mem[246], cpu.mem[247] = tick_limit, 1, 0
    cpu.mem[VEC_TIMER], cpu.mem[VEC_SYSCALL], cpu.mem[VEC_FAULT] = 208, 192, 206
    cpu.pc = 226            # 커널 모드로 시작해 IRET으로 사용자 프로그램에 들어간다
    return cpu


def show(cpu, limit=100):
    while not cpu.halted and cpu.steps < limit:
        mode = cpu.mode
        here = cpu.step()
        print(f"{here:3} {mode:<6} {OPNAMES.get(cpu.ir, '?'):<7} {cpu.arg:3} acc={cpu.acc:3}")
    print("트랩:", cpu.log, "출력:", cpu.out)


print('준비 완료:', boot([LOADI, 7, SYSCALL, 1, SYSCALL, 0]).run().out)"""),
    ("md", """## 1. 원인 분류와 돌아갈 주소

`is_async(cause)`는 원인이 비동기 인터럽트면 `True`, 명령 실행 중 생긴 예외면 `False`를 돌려준다. 원인은 `"packet"`(패킷 도착), `"timer"`, `"page_fault"`, `"syscall"`, `"divide"`(0으로 나누기) 중 하나다. `resume_addr(kind, addr)`는 `addr`번지 명령에서 예외가 났을 때 처리 뒤 돌아갈 주소다. `kind`가 `"fault"`면 같은 명령, `"trap"`이면 다음 명령(가상 CPU처럼 명령이 두 칸)이다.

<details><summary>힌트</summary>

바깥 장치가 거는 것만 비동기다. 폴트는 실행 전에, 트랩은 실행 뒤에 알린다.

</details>"""),
    ("todo", """def is_async(cause):
    return ...


def resume_addr(kind, addr):
    return ...""", """def is_async(cause):
    return cause in ("packet", "timer")


def resume_addr(kind, addr):
    return addr if kind == "fault" else addr + 2"""),
    ("run", """assert [is_async(c) for c in ("packet", "timer", "page_fault", "syscall", "divide")] == [True, True, False, False, False]
assert resume_addr("fault", 10) == 10 and resume_addr("trap", 10) == 12
print('통과')"""),
    ("sol", """페이지 부재처럼 원인을 고치면 같은 명령을 다시 해야 하는 경우가 폴트다. 시스템 콜은 일을 마치고 다음 명령으로 이어 가므로 9-4절의 `hello`가 4번지로 돌아왔다."""),
    ("md", """## 2. 시스템 콜로 3, 2, 1 출력하기

사용자 프로그램 `COUNT_PROG`를 쓴다. 3, 2, 1을 차례로 출력하고 종료한다. 사용자 모드이므로 `OUT`과 `HALT`는 쓸 수 없다. 출력은 `SYSCALL 1`(누산기 값을 출력), 종료는 `SYSCALL 0`이다. 100번지에 상수 1을 두고 빼는 데 쓴다.

<details><summary>힌트</summary>

6-6절의 countdown에서 `OUT 0`을 `SYSCALL 1`로, `HALT 0`을 `SYSCALL 0`으로 바꾸고, 상수 칸을 100번지로 옮긴다. 커널이 누산기를 지켜 주므로 시스템 콜 뒤에도 누산기는 그대로다.

</details>"""),
    ("todo", """COUNT_PROG = [...]""", """COUNT_PROG = [
    LOADI, 1, STORE, 100,
    LOADI, 3,
    SYSCALL, 1,      # 6: 반복 시작
    SUB, 100,
    JZ, 14,
    JMP, 6,
    SYSCALL, 0,      # 14
]"""),
    ("run", """cpu = boot(COUNT_PROG)
cpu.run(limit=500)
assert cpu.halted and cpu.out == [3, 2, 1]
assert all("예외" not in why for _, why in cpu.log), cpu.log
assert OUT not in COUNT_PROG[0::2] and HALT not in COUNT_PROG[0::2]
print('통과')"""),
    ("sol", """사용자 프로그램에 `OUT`이나 `HALT`가 있으면 예외 처리기로 가서 바로 끝난다. 커널 처리기가 248번지에 누산기를 맡겼다가 돌려주기 때문에 `SYSCALL 1` 뒤의 `SUB`가 맞는 값에서 1을 뺀다."""),
    ("md", """## 3. 타이머로 끝나는 단계 수

`boot(spin, timer=period, tick_limit=ticks)`가 멈추는 단계 수를 계산하는 `timer_steps(period, ticks)`를 쓴다. 부팅 `IRET`이 1단계, 한도에 닿지 않은 타이머 처리기는 8단계, 마지막 처리기는 `HALT`까지 7단계다.

<details><summary>힌트</summary>

1 + period로 첫 인터럽트, 그 뒤로는 (8 + period)마다 하나씩이다. 마지막 인터럽트 뒤에 7을 더한다.

</details>"""),
    ("todo", """def timer_steps(period, ticks):
    return ...""", """def timer_steps(period, ticks):
    last = 1 + period + (ticks - 1) * (8 + period)
    return last + 7"""),
    ("run", """spin = [JMP, 0]
for period in (1, 3, 5, 9):
    for ticks in (1, 2, 3):
        cpu = boot(spin, timer=period, tick_limit=ticks)
        cpu.run(limit=1000)
        assert cpu.halted and cpu.steps == timer_steps(period, ticks), (period, ticks, cpu.steps)
assert timer_steps(5, 3) == 39
print('통과')"""),
    ("sol", """period가 5이고 한도가 3이면 6, 19, 32단계에 인터럽트가 걸리고 39단계에 끝난다. 점검 셀은 공식과 실제 실행을 열두 가지 조합에서 대조한다. 처리기가 길수록 사용자 프로그램이 쓰는 몫이 줄어든다."""),
    ("md", """## 4. 새 시스템 콜: 2번 getpid

시스템 콜 2번을 더한다. 2번은 누산기에 이 프로그램의 번호(244번지 값)를 넣고 돌아간다. 새 처리기 `NEW_SYSCALL`을 빈 커널 영역 228번지부터 넣고 트랩 표의 시스템 콜 칸을 228로 바꾼다. 처리기는 0번이면 기존 204번지(`HALT`)로, 1번이면 기존 198번지(맡긴 값을 출력하고 돌아가기)로 보낸다. 246번지에는 상수 1이 있다.

<details><summary>힌트</summary>

`STORE 248`, `LOAD CAUSE`, `JZ 204`, `SUB 246`, `JZ 198`, `LOAD 244`, `IRET 0`. 2번에서는 맡긴 누산기를 되돌리지 않는다. 결과를 누산기로 돌려주는 것이 이 시스템 콜의 일이다.

</details>"""),
    ("todo", """NEW_SYSCALL = [...]""", """NEW_SYSCALL = [STORE, 248, LOAD, CAUSE, JZ, 204,
               SUB, 246, JZ, 198,
               LOAD, 244, IRET, 0]"""),
    ("run", """def boot_v2(prog, pid):
    cpu = boot(prog)
    cpu.mem[228:228 + len(NEW_SYSCALL)] = NEW_SYSCALL
    cpu.mem[VEC_SYSCALL] = 228
    cpu.mem[244] = pid
    return cpu


assert len(NEW_SYSCALL) <= 16
prog = [SYSCALL, 2, STORE, 100, LOADI, 5, SYSCALL, 1, LOAD, 100, SYSCALL, 1, SYSCALL, 0]
cpu = boot_v2(prog, pid=42).run(limit=500)
assert cpu.halted and cpu.out == [5, 42] and cpu.mem[100] == 42
cpu = boot_v2([LOADI, 9, SYSCALL, 1, SYSCALL, 0], pid=1).run()
assert cpu.out == [9]
print('통과')"""),
    ("sol", """번호를 하나씩 빼며 `JZ`로 갈래를 나누는 것은 커널이 시스템 콜 번호로 처리기를 고르는 일을 흉내 낸 것이다. Linux에서는 9-6절처럼 번호가 `rax`로 들어오고 결과도 `rax`로 돌아온다. 사용자 프로그램은 244번지를 직접 읽을 수 없으므로(커널 영역) 시스템 콜로만 번호를 얻는다."""),
    ("md", """## 5. strace 한 줄 읽기

strace 기록 한 줄에서 `(시스템 콜 이름, 반환값, 오류 이름)`을 꺼내는 `parse_strace(line)`을 쓴다. 오류가 없으면 오류 이름은 `None`이다. 반환값은 `=` 뒤의 정수다.

<details><summary>힌트</summary>

`re.match(r"(\\w+)\\(.*\\)\\s*= (-?\\d+)(?: (\\w+))?", line)`.

</details>"""),
    ("todo", """import re


def parse_strace(line):
    return ...""", """import re


def parse_strace(line):
    m = re.match(r"(\\w+)\\(.*\\)\\s*= (-?\\d+)(?: (\\w+))?", line)
    return m.group(1), int(m.group(2)), m.group(3)"""),
    ("run", """assert parse_strace(r'write(1, "hello\\n", 6)                  = 6') == ("write", 6, None)
assert parse_strace('write(99, "h", 1)                       = -1 EBADF (Bad file descriptor)') == ("write", -1, "EBADF")
assert parse_strace('openat(AT_FDCWD, "x", O_RDONLY) = -1 ENOENT (No such file or directory)') == ("openat", -1, "ENOENT")
print('통과')"""),
    ("sol", """반환값 -1과 오류 이름이 함께 나오면 감싼 함수는 -1을 돌려주고 `errno`를 그 오류로 정한다. Python은 같은 상황에서 `OSError`를 내고 `e.errno`에 번호를 담는다(9-6절)."""),
    ("md", """## 정리

사용자 프로그램은 위험한 일을 직접 하지 못하고 시스템 콜로 부탁한다. 커널은 트랩 표로 처리기를 찾고, 타이머 인터럽트로 언제든 제어를 되찾는다. 10장에서는 커널이 관리하는 실행 단위인 프로세스를 다룬다."""),
]
