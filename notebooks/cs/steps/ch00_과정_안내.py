CELLS = [
    ("md", """# 0장 실습 · Python 읽기와 노트북 사용법

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 점검 셀은 고치지 않는다. 모두 풀면 커널을 다시 시작하고 위에서부터 모두 실행한다. 표준 라이브러리만 쓴다."""),
    ("run", """import sys
print(sys.version_info[:2])"""),
    ("md", """## 1. 합계와 평균

점수 리스트를 받아 `(합계, 평균)` 튜플을 돌려준다. 리스트는 비어 있지 않다고 가정한다.

<details><summary>힌트</summary>

`for`로 더하거나 `sum`을 쓴다. 평균은 `/`로 나눈다.

</details>"""),
    ("todo", """def total_and_mean(scores):
    return ...""", """def total_and_mean(scores):
    total = 0
    for s in scores:
        total += s
    return total, total / len(scores)"""),
    ("run", """assert total_and_mean([70, 85, 90]) == (245, 245 / 3)
assert total_and_mean([4]) == (4, 4.0)
print('통과')"""),
    ("sol", """합계는 반복문으로 더하고, 평균은 합계를 개수로 나눈다. `/`는 정수끼리 나눠도 실수를 돌려준다."""),
    ("md", """## 2. 위쪽과 아래쪽으로 나누기

0-5절의 `split_byte`를 다시 쓴다. `x`를 `2 ** low_bits`로 나눈 몫과 나머지를 튜플로 돌려준다. `low_bits`의 기본값은 4다.

<details><summary>힌트</summary>

몫은 `//`, 나머지는 `%`다.

</details>"""),
    ("todo", """def split_byte(x, low_bits=4):
    return ...""", """def split_byte(x, low_bits=4):
    return x // (2 ** low_bits), x % (2 ** low_bits)"""),
    ("run", """assert split_byte(182) == (11, 6)
assert split_byte(182, low_bits=2) == (45, 2)
assert split_byte(200, low_bits=3) == (25, 0)
print('통과')"""),
    ("sol", """기본값이 있는 매개변수는 인자를 넘기지 않으면 기본값을 쓴다. `return a, b`는 튜플 하나를 돌려준다."""),
    ("md", """## 3. 글자 세기

문자열의 글자마다 나온 횟수를 딕셔너리로 센다. 딕셔너리는 처음 넣은 순서를 기억하므로 처음 나온 순서대로 들어간다.

<details><summary>힌트</summary>

`counts.get(ch, 0) + 1`을 쓰면 처음 보는 글자도 처리할 수 있다.

</details>"""),
    ("todo", """def count_chars(text):
    return ...""", """def count_chars(text):
    counts = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    return counts"""),
    ("run", """assert count_chars("banana") == {'b': 1, 'a': 3, 'n': 2}
assert list(count_chars("abcabb")) == ['a', 'b', 'c']
assert count_chars("") == {}
print('통과')"""),
    ("sol", """`get`의 둘째 인자는 키가 없을 때 돌려줄 값이다. 빈 문자열이면 반복이 한 번도 돌지 않아 빈 딕셔너리가 남는다."""),
    ("md", """## 4. 2로 계속 나누기

0 이상의 정수 `n`을 2로 계속 나눈 나머지를 모아, 큰 자리부터 읽은 리스트로 돌려준다. `n`이 0이면 `[0]`을 돌려준다.

<details><summary>힌트</summary>

0-5절 예제 5처럼 `while n > 0:` 안에서 `n % 2`를 모으고 마지막에 `[::-1]`로 뒤집는다. 0은 따로 처리한다.

</details>"""),
    ("todo", """def binary_digits(n):
    return ...""", """def binary_digits(n):
    if n == 0:
        return [0]
    digits = []
    while n > 0:
        digits.append(n % 2)
        n //= 2
    return digits[::-1]"""),
    ("run", """assert binary_digits(13) == [1, 1, 0, 1]
assert binary_digits(6) == [1, 1, 0]
assert binary_digits(0) == [0] and binary_digits(1) == [1]
print('통과')"""),
    ("sol", """나머지는 낮은 자리부터 나오므로 마지막에 뒤집는다. 0은 반복이 한 번도 돌지 않으므로 따로 `[0]`을 돌려준다."""),
    ("md", """## 5. 상태를 가진 클래스

`Counter`에 `reset` 메서드를 더한다. `reset()`은 값을 처음 만들 때의 시작값으로 되돌리고, 되돌린 값을 돌려준다.

<details><summary>힌트</summary>

`__init__`에서 시작값을 `self.start`에 따로 저장해 둔다.

</details>"""),
    ("todo", """class Counter:
    def __init__(self, start=0):
        self.value = start

    def tick(self, step=1):
        self.value += step
        return self.value

    def reset(self):
        return ...""", """class Counter:
    def __init__(self, start=0):
        self.start = start
        self.value = start

    def tick(self, step=1):
        self.value += step
        return self.value

    def reset(self):
        self.value = self.start
        return self.value"""),
    ("run", """c = Counter(10)
c.tick(); c.tick(5)
assert c.value == 16
assert c.reset() == 10 and c.value == 10
assert c.tick() == 11
print('통과')"""),
    ("sol", """객체는 메서드 호출 사이에 상태를 기억한다. 되돌릴 값을 기억하려면 그 값도 속성으로 저장해야 한다."""),
]
