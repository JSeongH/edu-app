CELLS = [
    ("md", """# 19장 실습 · 계산기 인터프리터와 컴파일러

토큰화 → 구문 분석 → 해석 실행, 그리고 스택 기계 코드 생성 → 실행을 차례로 만든다. 트리는 본문과 같은 튜플 모양 `("num", 값)`, `("neg", 자식)`, `("bin", 연산자, 왼쪽, 오른쪽)`이다. 빈칸을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 전체를 다시 실행한다."""),
    ("run", """import ast
import operator
import re

OPS = {"+": operator.add, "-": operator.sub, "*": operator.mul,
       "/": operator.truediv, "//": operator.floordiv, "**": operator.pow}

def make_tokenizer(spec):
    master = re.compile("|".join(f"(?P<{name}>{pat})" for name, pat in spec))

    def tokenize(src):
        tokens = []
        for m in master.finditer(src):
            kind, text = m.lastgroup, m.group()
            if kind == "SKIP":
                continue
            if kind == "ERROR":
                raise SyntaxError(f"{m.start()}번 글자 {text!r}를 알 수 없다")
            tokens.append((kind, int(text) if kind == "NUM" else text))
        return tokens

    return tokenize"""),
    ("md", """## 1. 토큰 패턴의 순서

연산자 `+ - * / // ** ( )`, 음이 아닌 정수, 공백을 나누는 `TOKEN_SPEC`을 만든다. 종류 이름은 `NUM`, `OP`, `SKIP`, `ERROR`이고 `ERROR`는 맨 끝에서 아무 글자 하나(`.`)에 맞는다. `**`와 `//`가 한 토큰으로 잡히게 갈래 순서를 정한다.

<details><summary>힌트</summary>

`|`는 왼쪽 갈래부터 시도하고 맞으면 멈춘다. 두 글자 연산자를 한 글자 연산자보다 앞에 둔다.

</details>"""),
    ("todo", """TOKEN_SPEC = ...""", """TOKEN_SPEC = [
    ("NUM", r"\\d+"),
    ("OP", r"\\*\\*|//|[+\\-*/()]"),
    ("SKIP", r"[ \\t]+"),
    ("ERROR", r"."),
]"""),
    ("run", """tokenize = make_tokenizer(TOKEN_SPEC)
assert tokenize("2**3 // 4") == [("NUM", 2), ("OP", "**"), ("NUM", 3), ("OP", "//"), ("NUM", 4)]
assert tokenize("(10-2)*3/4") == [("OP", "("), ("NUM", 10), ("OP", "-"), ("NUM", 2), ("OP", ")"),
                                  ("OP", "*"), ("NUM", 3), ("OP", "/"), ("NUM", 4)]
try:
    tokenize("1 & 2")
    raise AssertionError("&에서 SyntaxError가 나야 한다")
except SyntaxError:
    pass
print('통과')"""),
    ("sol", """두 글자 연산자를 앞에 두면 `**`가 `*` 두 개로, `//`가 `/` 두 개로 잘리지 않는다. 문자 집합 안의 `-`는 범위 기호로 읽히지 않게 `\\-`로 쓴다. ERROR 갈래가 맨 끝에 있어야 다른 갈래를 먼저 시도하고, 맞는 것이 없는 글자만 잡는다."""),
    ("md", """## 2. 재귀 하강: expr와 term

아래 `Parser`에는 `factor`, `power`, `atom`이 이미 있다. 문법은 본문 19-4절과 같고 `//`는 `*`·`/`와 같은 층이다.

- `expr : term (('+' | '-') term)*`
- `term : factor (('*' | '/' | '//') factor)*`

`expr`와 `term`을 반복문으로 채워 왼쪽 결합이 되게 한다.

<details><summary>힌트</summary>

`node = self.term()`으로 시작해, `self.peek()`가 연산자인 동안 `node = ("bin", op, node, self.term())`로 키운다.

</details>"""),
    ("todo", """class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def peek(self):
        return self.tokens[self.pos][1] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        if self.pos == len(self.tokens):
            raise SyntaxError("식이 너무 일찍 끝났다")
        kind, value = self.tokens[self.pos]
        if expected is not None and value != expected:
            raise SyntaxError(f"{expected!r}가 와야 하는데 {value!r}가 왔다")
        self.pos += 1
        return kind, value

    def expr(self):
        ...

    def term(self):
        ...

    def factor(self):
        if self.peek() == "-":
            self.take("-")
            return ("neg", self.factor())
        return self.power()

    def power(self):
        node = self.atom()
        if self.peek() == "**":
            self.take("**")
            node = ("bin", "**", node, self.factor())
        return node

    def atom(self):
        if self.peek() == "(":
            self.take("(")
            node = self.expr()
            self.take(")")
            return node
        kind, value = self.take()
        if kind != "NUM":
            raise SyntaxError(f"숫자나 '('가 와야 하는데 {value!r}가 왔다")
        return ("num", value)""", """class Parser:
    def __init__(self, tokens):
        self.tokens, self.pos = tokens, 0

    def peek(self):
        return self.tokens[self.pos][1] if self.pos < len(self.tokens) else None

    def take(self, expected=None):
        if self.pos == len(self.tokens):
            raise SyntaxError("식이 너무 일찍 끝났다")
        kind, value = self.tokens[self.pos]
        if expected is not None and value != expected:
            raise SyntaxError(f"{expected!r}가 와야 하는데 {value!r}가 왔다")
        self.pos += 1
        return kind, value

    def expr(self):
        node = self.term()
        while self.peek() in ("+", "-"):
            op = self.take()[1]
            node = ("bin", op, node, self.term())
        return node

    def term(self):
        node = self.factor()
        while self.peek() in ("*", "/", "//"):
            op = self.take()[1]
            node = ("bin", op, node, self.factor())
        return node

    def factor(self):
        if self.peek() == "-":
            self.take("-")
            return ("neg", self.factor())
        return self.power()

    def power(self):
        node = self.atom()
        if self.peek() == "**":
            self.take("**")
            node = ("bin", "**", node, self.factor())
        return node

    def atom(self):
        if self.peek() == "(":
            self.take("(")
            node = self.expr()
            self.take(")")
            return node
        kind, value = self.take()
        if kind != "NUM":
            raise SyntaxError(f"숫자나 '('가 와야 하는데 {value!r}가 왔다")
        return ("num", value)"""),
    ("run", """def parse(src):
    p = Parser(tokenize(src))
    node = p.expr()
    if p.pos != len(p.tokens):
        raise SyntaxError(f"{p.peek()!r}부터는 읽지 못했다")
    return node

assert parse("1 - 2 - 3") == ("bin", "-", ("bin", "-", ("num", 1), ("num", 2)), ("num", 3))
assert parse("2 * (3 + 4)") == ("bin", "*", ("num", 2), ("bin", "+", ("num", 3), ("num", 4)))
assert parse("100 // 10 // 5") == ("bin", "//", ("bin", "//", ("num", 100), ("num", 10)), ("num", 5))
assert parse("1 + 2 * 3")[1] == "+"
print('통과')"""),
    ("sol", """반복문 안에서 지금까지의 트리를 왼쪽 자식으로 넣으므로 같은 층의 연산자는 왼쪽부터 묶인다. `expr`는 한 층 아래인 `term`만 부르므로 `*`·`/`·`//`가 먼저 묶인다. 규칙을 `expr : expr '+' term`처럼 왼쪽 재귀로 옮기면 토큰을 읽기 전에 자기 자신을 부르므로 반복문으로 바꿨다."""),
    ("md", """## 3. 트리 해석

`evaluate(node)`는 트리의 값을 돌려준다. 이항 연산은 `OPS[연산자](왼쪽 값, 오른쪽 값)`이다.

<details><summary>힌트</summary>

세 모양을 `node[0]`으로 나눈다. 자식을 먼저 계산한다.

</details>"""),
    ("todo", """def evaluate(node):
    ...""", """def evaluate(node):
    if node[0] == "num":
        return node[1]
    if node[0] == "neg":
        return -evaluate(node[1])
    _, op, left, right = node
    return OPS[op](evaluate(left), evaluate(right))"""),
    ("run", """tests = ["2 * (3 + 4) - 5", "1 - 2 - 3", "2 ** 3 ** 2", "-2 ** 2", "7 / 2", "(1 + 2) * -3", "100 // 10 // 5", "-(4 - 6) ** 2"]
for s in tests:
    assert evaluate(parse(s)) == eval(s), s
print('통과')"""),
    ("sol", """`eval`은 우리가 직접 적은 식을 대조하는 데만 쓴다. 여덟 식 모두 Python과 같은 값이므로 우선순위와 결합 방향이 Python 문법과 같다. `-(4 - 6) ** 2`는 단항 빼기가 거듭제곱보다 바깥이라 −4다."""),
    ("md", """## 4. 코드 생성

`compile_tree(node)`는 트리를 `("PUSH", 값)`, `("NEG", None)`, `("BINARY", 연산자)` 명령 목록으로 바꾼다. 왼쪽 자식, 오른쪽 자식, 연산자 순서다.

<details><summary>힌트</summary>

빈 목록을 하나 만들고, 재귀로 자식의 명령을 먼저 붙인 뒤 자기 명령을 붙인다.

</details>"""),
    ("todo", """def compile_tree(node):
    ...""", """def compile_tree(node):
    if node[0] == "num":
        return [("PUSH", node[1])]
    if node[0] == "neg":
        return compile_tree(node[1]) + [("NEG", None)]
    _, op, left, right = node
    return compile_tree(left) + compile_tree(right) + [("BINARY", op)]"""),
    ("run", """assert compile_tree(parse("2 * (3 + 4) - 5")) == [
    ("PUSH", 2), ("PUSH", 3), ("PUSH", 4), ("BINARY", "+"), ("BINARY", "*"), ("PUSH", 5), ("BINARY", "-")]
assert compile_tree(parse("-1")) == [("PUSH", 1), ("NEG", None)]
print('통과')"""),
    ("sol", """후위 순서로 읽으면 연산자가 나올 때 그 피연산자들은 이미 스택에 올라가 있다. 괄호는 트리 모양에 녹아 있으므로 명령이 되지 않는다."""),
    ("md", """## 5. 스택 기계

`run_stack(code)`는 명령을 차례로 실행하고 마지막에 스택에 남은 값 하나를 돌려준다. 연산 명령은 먼저 꺼낸 값이 오른쪽(rhs)이다.

<details><summary>힌트</summary>

`rhs = stack.pop()`, `lhs = stack.pop()`, `stack.append(OPS[arg](lhs, rhs))`.

</details>"""),
    ("todo", """def run_stack(code):
    ...""", """def run_stack(code):
    stack = []
    for op, arg in code:
        if op == "PUSH":
            stack.append(arg)
        elif op == "NEG":
            stack.append(-stack.pop())
        else:
            rhs = stack.pop()
            lhs = stack.pop()
            stack.append(OPS[arg](lhs, rhs))
    return stack.pop()"""),
    ("run", """for s in tests:
    assert run_stack(compile_tree(parse(s))) == evaluate(parse(s)), s
assert run_stack([("PUSH", 7), ("PUSH", 2), ("BINARY", "-")]) == 5
print('통과')"""),
    ("sol", """해석기와 스택 기계가 같은 값을 낸다. 7, 2를 넣고 빼면 먼저 나오는 2가 오른쪽 피연산자이므로 7 − 2 = 5다. 순서를 바꾸면 빼기·나누기·거듭제곱이 틀린다."""),
    ("md", """## 6. 스택 깊이

스택 기계를 하드웨어나 고정 크기 배열로 만든다면 스택이 몇 칸 필요한지 알아야 한다. `max_depth(code)`는 명령을 실행하는 동안 스택에 동시에 올라간 값의 최대 개수를 돌려준다. 값은 계산하지 않고 개수만 센다. PUSH는 +1, NEG는 0, BINARY는 −1이다.

<details><summary>힌트</summary>

현재 깊이를 바꾼 뒤 최댓값을 갱신한다.

</details>"""),
    ("todo", """def max_depth(code):
    ...""", """def max_depth(code):
    depth = best = 0
    for op, _ in code:
        depth += {"PUSH": 1, "NEG": 0, "BINARY": -1}[op]
        best = max(best, depth)
    return best"""),
    ("run", """assert max_depth(compile_tree(parse("2 * (3 + 4) - 5"))) == 3
assert max_depth(compile_tree(parse("1 + 2 + 3 + 4"))) == 2
assert max_depth(compile_tree(parse("1 + (2 + (3 + 4))"))) == 4
assert max_depth(compile_tree(parse("-5"))) == 1
print('통과')"""),
    ("sol", """왼쪽 결합인 `1 + 2 + 3 + 4`는 더할 때마다 값을 하나로 줄이므로 스택이 두 칸이면 된다. 오른쪽으로 깊어지는 `1 + (2 + (3 + 4))`는 네 값을 모두 올려 둔 뒤에야 더하기 시작하므로 네 칸이 필요하다. 같은 값이어도 트리 모양이 필요한 기억 공간을 정한다."""),
]
