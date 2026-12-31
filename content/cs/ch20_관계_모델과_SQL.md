---
title: 관계 모델과 SQL
description: 동아리 도서 대출 기록을 한 장짜리 표에서 세 테이블로 나누고, 키와 제약, 조인, 집계로 질문에 답한다.
chapter: 20
order: 20
minutes:
  read: 50
  practice: 60
prerequisites: [0, 19]
objectives:
  - text: "한 장짜리 표에서 갱신·삽입·삭제 이상을 찾는다"
    check: quiz
  - text: "기본 키·외래 키·NOT NULL 제약으로 잘못된 행을 막는다"
    check: quiz
  - text: "WHERE, ORDER BY, NULL 비교로 원하는 행을 고른다"
    check: quiz
  - text: "내부 조인, 왼쪽 외부 조인, GROUP BY 결과의 행 수를 예측한다"
    check: quiz
  - text: "함수 종속으로 표를 나누고 매개변수로 질의를 만든다"
    check: quiz
  - text: "실습 노트북 20을 끝낸다"
    check: notebook
---

동아리 책장의 대출 기록을 표 하나에 적어 왔다. 한 줄에 회원 이름, 학과, 책 제목, 저자, 빌린 날을 쓴다. 민지가 물리학과에서 수학과로 옮겼다. **몇 줄을 고쳐야 할까?** 민지가 빌린 책이 두 권이면 두 줄이다. 한 줄만 고치면 민지의 학과가 둘이 된다. 이 장은 이런 모순이 생기지 않게 데이터를 여러 테이블로 나누고, 나눈 테이블을 다시 이어 질문에 답하는 방법을 배운다. 웹 서비스의 회원, 주문, 게시글은 이런 테이블에 저장하는 경우가 많아, 서버 프로그램을 짜면 이 장의 질의를 자주 만난다. [19장](/cs/ch19/)에서 계산식을 토큰과 구문 트리로 읽었다. SQL 문장도 같은 방식으로 해석되지만, 이 장에서는 해석기 안쪽보다 문장이 내는 결과에 집중한다. 읽기 50분, 실습 60분을 잡는다.

![회원 4명의 members, 책 4권의 books, 대출 4건의 loans 테이블이 있고, loans의 member_id와 book_id 열이 각각 members.id와 books.id를 가리키는 화살표로 이어진 그림](/figures/cs/ch20_tables.svg)

**그림 설명.** 20-3절에서 만드는 세 테이블이다. 왼쪽 `members`에는 회원 4명(1 민지, 2 도윤, 3 서아, 4 하준), 오른쪽 `books`에는 책 4권(10~13번)이 있다. 가운데 `loans`의 대출 4건은 회원과 책을 번호로만 가리킨다. 화살표 두 개가 외래 키다(20-4절). 하준(4번)과 13번 책 「컴퓨터 구조」에는 대출이 없어서 화살표가 닿지 않는다. 이 빈자리가 20-6절 외부 조인의 결과를 가른다.

## 20-1. 이 장의 목표

실행은 모두 Python 3.12 표준 라이브러리의 `sqlite3` 모듈로 한다. 따로 설치할 것은 없다. 데이터베이스는 메모리 안에만 만들므로 파일이 남지 않는다.

| 목표 | 완료 기준 |
|---|---|
| 한 장짜리 표에서 갱신·삽입·삭제 이상을 찾는다 | 학과 변경, 새 회원 등록, 대출 삭제에서 각각 무엇이 틀어지는지 말한다 |
| 기본 키·외래 키·NOT NULL 제약으로 잘못된 행을 막는다 | 중복 번호, 빈 이름, 없는 회원의 대출이 어떤 오류로 거부되는지 예측한다 |
| WHERE, ORDER BY, NULL 비교로 원하는 행을 고른다 | `= NULL`과 `IS NULL`의 결과 차이를 설명한다 |
| 내부 조인, 왼쪽 외부 조인, GROUP BY 결과의 행 수를 예측한다 | 외부 조인 뒤 `COUNT(*)`와 `COUNT(열)`이 다른 이유를 말한다 |
| 함수 종속으로 표를 나누고 매개변수로 질의를 만든다 | 함수 종속을 확인해 표를 나누고, 입력값을 `?` 자리에 넣는다 |
| 실습 노트북 20을 끝낸다 | 문제 노트북의 빈칸을 모두 채우고 점검 셀을 통과한다 |

## 20-2. 한 장짜리 표의 문제

먼저 지금까지 써 온 방식 그대로 표 하나를 만든다. 데이터를 표 모양으로 저장하고 질의하는 시스템을 **관계형 데이터베이스**(relational database)라고 한다. 이런 데이터베이스에 내리는 명령 언어가 **SQL**(Structured Query Language)이다. `sqlite3`은 파일 하나 또는 메모리에 데이터베이스를 만드는 SQLite를 Python에서 부르는 모듈이다.

```python
import sqlite3

flat = sqlite3.connect(":memory:")
flat.execute("CREATE TABLE flat (member TEXT, dept TEXT, title TEXT, author TEXT, day TEXT)")
flat.executemany("INSERT INTO flat VALUES (?, ?, ?, ?, ?)", [
    ("민지", "물리", "파이썬 입문", "정한결", "2026-03-02"),
    ("민지", "물리", "자료 구조", "오세린", "2026-03-05"),
    ("도윤", "화학", "파이썬 입문", "정한결", "2026-03-06"),
    ("서아", "물리", "운영체제", "한도현", "2026-03-09"),
])
flat.execute("UPDATE flat SET dept = '수학' WHERE member = '민지' AND day = '2026-03-02'")
for row in flat.execute("SELECT member, dept, day FROM flat WHERE member = '민지' ORDER BY day"):
    print(row)
```

```output
('민지', '수학', '2026-03-02')
('민지', '물리', '2026-03-05')
```
`CREATE TABLE`은 표의 열 이름과 형식을 정하고, `INSERT`는 행을 넣고, `UPDATE`는 조건에 맞는 행의 값을 바꾼다. 여기서는 일부러 한 줄만 고쳤다. 민지 한 사람의 학과가 이제 두 가지다. 같은 사실을 여러 줄에 반복해 적었기 때문에 생긴 모순이다. 이것을 **갱신 이상**(update anomaly)이라고 한다.

같은 표에는 문제가 두 가지 더 있다. 새로 가입한 하준은 아직 빌린 책이 없다. 그런데 이 표의 한 줄은 대출 한 건이므로 하준의 학과를 적을 줄이 없다. 책 제목 칸을 비워 둔 가짜 대출을 만들어야 한다. 이것이 **삽입 이상**(insertion anomaly)이다. 반대로 지우면 어떻게 될까?

```python
flat.execute("DELETE FROM flat WHERE member = '서아'")
print(flat.execute("SELECT COUNT(*) FROM flat WHERE title = '운영체제'").fetchone()[0])
```

```output
0
```
서아의 대출 기록을 지웠더니 「운영체제」의 저자가 한도현이라는 사실도 함께 사라졌다. 대출 한 건을 지우려 했을 뿐인데 책 정보가 없어졌다. 이것이 **삭제 이상**(deletion anomaly)이다. 세 이상의 뿌리는 같다. 회원에 대한 사실, 책에 대한 사실, 대출에 대한 사실이 한 줄에 섞여 있다.

::quiz{id="ch20-i01"}

## 20-3. 관계, 행, 열, 스키마

해결책은 사실의 종류마다 테이블을 따로 두는 것이다. 관계 모델에서 테이블 하나를 **관계**(relation)라고 부른다. 테이블의 가로줄은 **행**(row), 세로줄은 **열**(column)이다. 테이블 이름과 열 이름, 열의 형식과 제약을 적은 설계도를 **스키마**(schema)라고 한다.

```python
con = sqlite3.connect(":memory:", autocommit=True)
con.executescript("""
CREATE TABLE members (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    dept TEXT NOT NULL
);
CREATE TABLE books (
    id     INTEGER PRIMARY KEY,
    title  TEXT NOT NULL UNIQUE,
    author TEXT NOT NULL
);
CREATE TABLE loans (
    id        INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id   INTEGER NOT NULL REFERENCES books(id),
    day       TEXT NOT NULL,
    returned  TEXT
);
INSERT INTO members VALUES (1, '민지', '물리'), (2, '도윤', '화학'), (3, '서아', '물리'), (4, '하준', '수학');
INSERT INTO books VALUES (10, '파이썬 입문', '정한결'), (11, '자료 구조', '오세린'),
                         (12, '운영체제', '한도현'), (13, '컴퓨터 구조', '윤가람');
INSERT INTO loans VALUES (1, 1, 10, '2026-03-02', '2026-03-04'), (2, 1, 11, '2026-03-05', NULL),
                         (3, 2, 10, '2026-03-06', NULL), (4, 3, 12, '2026-03-09', '2026-03-12');
""")
for name in ("members", "books", "loans"):
    print(name, con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0])
```

```output
members 4
books 4
loans 4
```
`autocommit=True`는 문장마다 바로 반영되게 하는 설정이다. 여러 문장을 한 덩어리로 묶는 트랜잭션(→21장)은 다음 장에서 다루므로 이 장에서는 이 설정을 쓴다. `executescript`는 세미콜론으로 나눈 여러 문장을 한 번에 실행한다. 이제 민지의 학과는 `members`의 한 줄에만 있다. 학과를 바꿀 때 고칠 곳이 하나뿐이다. 하준은 대출이 없어도 `members`에 들어간다. 서아의 대출을 지워도 「운영체제」의 저자는 `books`에 남는다. 20-2절의 세 이상이 모두 사라졌다. `loans`의 `returned` 열은 아직 반납하지 않은 대출에서 `NULL`이다. `NULL`은 "값이 없음"을 나타내는 특별한 표시이고, 20-5절에서 비교할 때 조심할 점을 본다.

관계 모델에서 관계는 행의 집합이다. 집합에는 순서가 없고, SQL도 행의 순서를 약속하지 않는다. 다만 SQL 테이블은 집합과 달리 같은 행을 여러 번 담을 수 있다. 20-2절의 `flat`처럼 키가 없는 테이블에 같은 행을 두 번 넣으면 두 줄이 모두 남는다. SQLite 문서도 `ORDER BY`가 없으면 여러 행이 나오는 순서는 정해지지 않는다고 적는다. 이 장의 질의는 결과가 두 줄 이상이면 모두 `ORDER BY`를 붙인다.

```python
for row in con.execute("SELECT id, name FROM members ORDER BY name"):
    print(row)
```

```output
(2, '도윤')
(1, '민지')
(3, '서아')
(4, '하준')
```
`ORDER BY name`은 이름 문자열 순서로 정렬한다. SQLite의 기본 비교 방식 BINARY는 문자열의 바이트를 그대로 비교한다. 이 네 이름에서는 그 순서가 가나다순과 같게 나왔다.

::quiz{id="ch20-i02"}

## 20-4. 키와 제약

`members`의 `id`처럼 테이블마다 행 하나를 정하는 데 쓰려고 골라 둔 열을 **기본 키**(primary key)라고 한다. 기본 키는 여러 열의 묶음일 수도 있다. SQLite 문서도 열 하나짜리와 여러 열짜리 기본 키를 모두 지원한다고 적는다. 기본 키 값(여러 열이면 값의 조합)은 테이블 안에서 겹칠 수 없다. 이 장에서 그냥 "키"라고 하면 행 하나를 정하는 열이나 열의 묶음을 뜻한다. `loans`의 `member_id`처럼 다른 테이블의 키를 가리키는 열은 **외래 키**(foreign key)다. 가리키는 대상은 보통 그 테이블의 기본 키다. 이렇게 데이터가 지켜야 할 규칙을 스키마에 적은 것을 **무결성 제약**(integrity constraint)이라고 한다. 규칙을 어기는 문장은 데이터베이스가 거부한다. 세 가지를 차례로 어겨 보자.

```python
def attempt(sql):
    try:
        con.execute(sql)
        print("들어감:", sql)
    except sqlite3.IntegrityError as e:
        print("거부:", e)

attempt("INSERT INTO members VALUES (1, '지호', '생명')")
attempt("INSERT INTO members VALUES (5, NULL, '생명')")
attempt("INSERT INTO books VALUES (14, '운영체제', '김다른')")
```

```output
거부: UNIQUE constraint failed: members.id
거부: NOT NULL constraint failed: members.name
거부: UNIQUE constraint failed: books.title
```
1번 회원이 이미 있으므로 첫 문장은 거부된다. 기본 키 중복도 오류 문구에는 `UNIQUE`로 나온다. 두 번째는 이름이 비었고, 세 번째는 `UNIQUE`를 붙인 제목이 겹친다. 오류 종류는 모두 `sqlite3.IntegrityError`다.

외래 키는 어떨까? 99번 회원은 없다. 그런 회원의 대출을 넣으면 거부될 것 같다.

```python
attempt("INSERT INTO loans VALUES (5, 99, 10, '2026-03-20', NULL)")
con.execute("DELETE FROM loans WHERE id = 5")
con.execute("PRAGMA foreign_keys = ON")
attempt("INSERT INTO loans VALUES (5, 99, 10, '2026-03-20', NULL)")
```

```output
들어감: INSERT INTO loans VALUES (5, 99, 10, '2026-03-20', NULL)
거부: FOREIGN KEY constraint failed
```
첫 시도는 들어갔다. SQLite는 하위 호환 때문에 외래 키 검사를 기본으로 끄고 있고, 연결마다 `PRAGMA foreign_keys = ON`으로 켜야 한다. 잘못 들어간 5번 대출을 지우고 검사를 켠 뒤에는 같은 문장이 거부됐다. 연결을 새로 열면 다시 꺼진 상태로 시작하므로 연결을 만들 때마다 켠다. 다른 데이터베이스 제품은 기본값이 다를 수 있다.

::quiz{id="ch20-i03"}

## 20-5. 행 고르기: WHERE, ORDER BY, NULL

`SELECT 열 FROM 테이블 WHERE 조건`은 조건이 참인 행만 고른다. 아직 반납하지 않은 대출을 찾아보자. 반납일이 `NULL`인 행이다. 아래 두 질의는 각각 몇 줄을 낼까?

```python
print(con.execute("SELECT COUNT(*) FROM loans WHERE returned = NULL").fetchone()[0])
print(con.execute("SELECT COUNT(*) FROM loans WHERE returned IS NULL").fetchone()[0])
print(con.execute("SELECT NULL = NULL, NULL IS NULL").fetchone())
```

```output
0
2
(None, 1)
```
`= NULL`은 한 줄도 고르지 못했다. SQL에서는 피연산자 하나라도 `NULL`이면 비교 결과가 참도 거짓도 아닌 `NULL`이 된다. 마지막 줄의 `NULL = NULL`도 `None`(Python으로 넘어온 `NULL`)이다. `WHERE`는 결과가 참인 행만 남기고, 거짓이거나 `NULL`인 행은 버린다. 그래서 값이 없는지 물을 때는 `IS NULL`을, 있는지 물을 때는 `IS NOT NULL`을 쓴다. `IS`는 `NULL`끼리 같다고 보고 1(참)을 돌려준다.

조건은 `AND`, `OR`로 묶고, 결과는 `ORDER BY`로 정렬하고, `LIMIT`로 개수를 자른다. 물리학과 회원이 빌린 대출을 날짜가 늦은 순으로 하나만 보자.

```python
sql = """
SELECT id, day FROM loans
WHERE member_id IN (SELECT id FROM members WHERE dept = '물리') AND returned IS NOT NULL
ORDER BY day DESC
LIMIT 1
"""
print(con.execute(sql).fetchall())
```

```output
[(4, '2026-03-09')]
```
괄호 안의 `SELECT`처럼 다른 질의 안에 든 질의를 **부속 질의**(subquery)라고 한다. 이 부속 질의는 물리학과 회원 번호 1과 3을 만든다. `IN`은 값이 그 목록에 있는지 본다. 반납을 마친 대출은 1번과 4번이고, 날짜를 내림차순(`DESC`)으로 정렬해 첫 줄만 남겼다. 날짜를 `'2026-03-09'`처럼 연-월-일 순서의 고정 길이 문자열로 적었기 때문에 문자열 순서가 날짜 순서와 같다.

::quiz{id="ch20-i04"}

## 20-6. 조인: 나눈 테이블을 다시 잇기

테이블을 나누면 "누가 무슨 책을 빌렸나"에 답하려고 세 테이블을 다시 이어야 한다. 이 연산을 **조인**(join)이라고 한다. 아래 질의는 몇 줄을 낼까? 대출이 4건이니 4줄을 예상할 수 있다.

```python
sql = """
SELECT l.id, m.name, b.title
FROM loans AS l
JOIN members AS m ON m.id = l.member_id
JOIN books AS b ON b.id = l.book_id
ORDER BY l.id
"""
for row in con.execute(sql):
    print(row)
```

```output
(1, '민지', '파이썬 입문')
(2, '민지', '자료 구조')
(3, '도윤', '파이썬 입문')
(4, '서아', '운영체제')
```
`JOIN … ON 조건`은 두 테이블의 행을 짝지어 조건이 참인 짝만 남긴다. 양쪽에 짝이 있는 행만 남기는 이 방식을 **내부 조인**(inner join)이라고 한다. `AS l`은 테이블에 짧은 별명을 붙인다. 대출마다 회원과 책이 정확히 하나씩 있으므로 4줄이 나왔다.

이번에는 회원 쪽에서 출발해 회원마다 빌린 책을 본다. 하준은 대출이 없다. 하준은 결과에 나올까?

```python
sql = """
SELECT m.name, l.id
FROM members AS m
LEFT JOIN loans AS l ON l.member_id = m.id
ORDER BY m.id, l.id
"""
for row in con.execute(sql):
    print(row)
```

```output
('민지', 1)
('민지', 2)
('도윤', 3)
('서아', 4)
('하준', None)
```
`LEFT JOIN`은 **왼쪽 외부 조인**(left outer join)이다. 왼쪽 테이블(`members`)의 행은 짝이 없어도 한 줄을 남기고, 오른쪽 열은 `NULL`로 채운다. 그래서 하준이 `None`과 함께 나왔다. 같은 질의를 `JOIN`으로 바꾸면 하준이 빠져 4줄이 된다. 민지는 대출이 두 건이라 두 줄로 늘어났다. 왼쪽 외부 조인의 행 수는 왼쪽 행 수가 아니라, 왼쪽 행마다 짝의 수(짝이 없으면 1)를 더한 값이다.

::quiz{id="ch20-i05"}

## 20-7. 집계: GROUP BY와 HAVING

회원마다 대출이 몇 건인지 세어 보자. `COUNT`처럼 여러 행을 값 하나로 줄이는 함수를 **집계 함수**(aggregate function)라고 한다. `GROUP BY`는 지정한 열의 값이 같은 행을 한 묶음으로 만들고, 묶음마다 결과 한 줄을 낸다. 아래 두 열은 하준에게 같은 수를 줄까?

```python
sql = """
SELECT m.name, COUNT(*), COUNT(l.id)
FROM members AS m
LEFT JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id
ORDER BY m.id
"""
for row in con.execute(sql):
    print(row)
```

```output
('민지', 2, 2)
('도윤', 1, 1)
('서아', 1, 1)
('하준', 1, 0)
```
하준의 `COUNT(*)`는 1, `COUNT(l.id)`는 0이다. `COUNT(*)`는 묶음 안의 행 수를 센다. 외부 조인이 하준에게 `NULL`로 채운 한 줄을 만들었으므로 1이다. `COUNT(열)`은 그 열이 `NULL`이 아닌 행만 센다. "대출이 몇 건인가"의 답은 0이므로 외부 조인 뒤에는 오른쪽 테이블에서 `NULL`이 될 수 없는 열(기본 키 `l.id` 등)을 센다. `NULL`이 들어갈 수 있는 `l.returned`를 세면 반납하지 않은 대출까지 빠져 민지가 1건, 도윤이 0건으로 나온다.

묶은 결과에 조건을 걸 때는 `HAVING`을 쓴다. `WHERE`는 묶기 전에 행을 거르고, `HAVING`은 묶은 뒤에 묶음을 거른다. 두 권 이상 빌린 회원과 학과별 회원 수를 함께 보자.

```python
print(con.execute("""
SELECT m.name FROM members AS m JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id HAVING COUNT(*) >= 2
""").fetchall())
print(con.execute("SELECT dept, COUNT(*) FROM members GROUP BY dept ORDER BY dept").fetchall())
```

```output
[('민지',)]
[('물리', 2), ('수학', 1), ('화학', 1)]
```
첫 질의는 결과가 한 줄이라 정렬하지 않았다. `COUNT(*) >= 2`는 묶음마다 한 번 계산된다. 이 조건을 `WHERE`에 쓰면 오류가 난다. 행을 거르는 시점에는 아직 묶음이 없기 때문이다.

::quiz{id="ch20-i06"}

## 20-8. 정규화: 함수 종속으로 표 나누기

20-3절에서는 20-2절의 표를 감으로 나눴다. 기준을 세워 보자. 열 X의 값이 같은 두 행은 언제나 열 Y의 값도 같을 때 "Y는 X에 **함수 종속**(functional dependency)한다"고 하고 X → Y로 쓴다. 회원 이름을 알면 학과가 정해지므로 member → dept다. 표에 담긴 행으로 이 성질을 확인하는 함수를 만들어 보자. 20-2절에서 표를 고치기 전의 네 행을 다시 쓴다.

```python
rows = [
    {"member": "민지", "dept": "물리", "title": "파이썬 입문", "author": "정한결", "day": "2026-03-02"},
    {"member": "민지", "dept": "물리", "title": "자료 구조", "author": "오세린", "day": "2026-03-05"},
    {"member": "도윤", "dept": "화학", "title": "파이썬 입문", "author": "정한결", "day": "2026-03-06"},
    {"member": "서아", "dept": "물리", "title": "운영체제", "author": "한도현", "day": "2026-03-09"},
]

def holds(rows, x, y):
    seen = {}
    for r in rows:
        key = tuple(r[c] for c in x)
        if seen.setdefault(key, r[y]) != r[y]:
            return False
    return True

print(holds(rows, ["member"], "dept"), holds(rows, ["title"], "author"))
print(holds(rows, ["member"], "title"), holds(rows, ["dept"], "member"))
print(holds(rows, ["member", "day"], "title"))
```

```output
True True
False False
True
```
member → dept와 title → author는 성립한다. member → title은 성립하지 않는다. 민지가 두 권을 빌렸기 때문이다. 물리학과 회원도 둘이므로 dept → member도 아니다. 회원 한 명이 하루에 한 권만 빌린다는 규칙을 두면, 이 표의 한 줄을 정하는 키는 (member, day)이고 키가 정해지면 제목도 정해진다.

행 네 개로 확인한 결과는 "지금 데이터에서 반례가 없다"는 뜻일 뿐이다. 함수 종속은 데이터가 아니라 업무 규칙에서 나온다. 같은 이름의 회원이 둘 가입하면 member → dept는 깨진다. 그래서 20-3절은 이름 대신 번호 `id`를 키로 썼다.

함수 종속을 기준으로 표를 나누는 일을 **데이터베이스 정규화**(database normalization)라고 한다. 3장의 유니코드 정규화와는 다른 뜻이다. IBM Db2 문서는 단계를 이렇게 정리한다.

| 단계 | 조건(IBM Db2 문서의 요지) | 20-2절 표에서 |
|---|---|---|
| **제1정규형**(first normal form) | 각 칸에 값이 하나만 있고 반복되는 열이 없다 | "빌린 책1, 빌린 책2" 열을 두지 않았으므로 만족한다 |
| **제2정규형**(second normal form) | 키가 아닌 열은 키 전체에 종속한다. 키의 일부에만 종속하면 위반이다 | dept는 키 (member, day) 중 member에만 종속하므로 위반이다 |
| **제3정규형**(third normal form) | 키가 아닌 열은 키에만 종속하고 다른 키가 아닌 열에 종속하지 않는다 | author는 키가 아닌 title에 종속하므로 위반이다 |

위반한 종속마다 그 종속을 테이블 하나로 떼어 낸다. member → dept는 `members`로, title → author는 `books`로 갔다. 남은 키와 제목은 `loans`가 된다. 떼어 낸 뒤에도 원래 정보가 그대로 남아 있을까? 조인으로 되돌려 확인한다.

```python
rebuilt = con.execute("""
SELECT m.name, m.dept, b.title, b.author, l.day
FROM loans AS l JOIN members AS m ON m.id = l.member_id JOIN books AS b ON b.id = l.book_id
""").fetchall()
original = [tuple(r.values()) for r in rows]
print(sorted(rebuilt) == sorted(original))
```

```output
True
```
나눈 세 테이블을 조인하면 원래 네 행이 정확히 나온다. 정보를 잃지 않고 나눴다. 대신 질문할 때마다 조인을 해야 한다. 조회가 아주 잦은 곳에서는 일부러 중복을 남기기도 하는데, 그때는 20-2절의 이상을 프로그램이 직접 막아야 한다.

::quiz{id="ch20-i07"}

## 20-9. 매개변수로 질의 만들기

검색창에 회원 이름을 받아 대출을 찾는 기능을 만든다고 하자. 입력을 문자열에 이어 붙이면 어떻게 될까? 보통 사용자는 "민지"를 넣는다. 아래는 다른 입력을 넣었다.

```python
typed = "x' OR '1'='1"
unsafe = f"SELECT COUNT(*) FROM members WHERE name = '{typed}'"
print(unsafe)
print(con.execute(unsafe).fetchone()[0])
print(con.execute("SELECT COUNT(*) FROM members WHERE name = ?", (typed,)).fetchone()[0])
```

```output
SELECT COUNT(*) FROM members WHERE name = 'x' OR '1'='1'
4
0
```
이어 붙인 문장에서는 입력 안의 작은따옴표가 문자열을 닫았다. 뒤의 `OR '1'='1'`은 언제나 참인 조건이 되어 회원 4명이 모두 나왔다. 입력이 데이터가 아니라 SQL 문장의 일부가 된 것이다. 이런 공격을 **SQL 삽입**(SQL injection)이라고 한다. Python 문서도 문자열 연산으로 질의를 조립하면 SQL 삽입에 취약하다고 경고한다.

세 번째 줄은 값 자리에 `?`를 두고 값을 따로 넘겼다. 이런 질의를 **매개변수화 질의**(parameterized query)라고 한다. SQLite는 문장을 먼저 해석하고 넘겨받은 값을 데이터로만 쓴다. 이름이 정확히 `x' OR '1'='1`인 회원은 없으므로 0이다. 값이 하나여도 `(typed,)`처럼 쉼표를 붙인 튜플로 넘긴다. 공격이 어떻게 보이고 어떻게 탐지하는지는 [네트워크 보안 12장](/netsec/ch12/)에서 이어서 다룬다.

`?`는 값 자리에만 쓸 수 있다. 테이블 이름이나 열 이름은 자리표시자로 바꿀 수 없다. 20-3절의 `f"SELECT COUNT(*) FROM {name}"`처럼 이름을 문자열로 이어야 할 때는 프로그램이 정한 이름 목록 안에서만 고른다.

::quiz{id="ch20-i08"}

## 20-10. 자주 나는 문제와 실습

| 증상(실제 오류 문구) | 원인 | 해결 |
|---|---|---|
| `sqlite3.OperationalError: no such table: member` | 테이블 이름 오타이거나, 다른 연결(새 `:memory:`)에 만들었다 | 이름을 확인하고 같은 연결 객체를 쓴다 |
| `sqlite3.ProgrammingError: Incorrect number of bindings supplied. The current statement uses 1, and there are 2 supplied.` | `("민지")`처럼 쉼표 없이 넘겨 문자열 두 글자가 값 두 개로 읽혔다 | `("민지",)`로 넘긴다 |
| `WHERE x = NULL`이 아무 행도 내지 않는다 | `NULL`과의 비교는 `NULL`이 된다 | `IS NULL`, `IS NOT NULL`을 쓴다 |
| 없는 회원 번호의 대출이 들어간다 | 외래 키 검사가 꺼져 있다 | 연결마다 `PRAGMA foreign_keys = ON` |
| `PRAGMA foreign_keys = ON`을 했는데도 검사가 안 된다 | 트랜잭션이 열린 상태에서 실행했다. SQLite 문서는 이 PRAGMA가 트랜잭션 안에서는 아무 일도 하지 않는다고 적는다 | 연결을 연 직후, 트랜잭션 밖에서 실행한다 |
| 외부 조인 뒤 대출 0건인 회원이 1건으로 나온다 | `COUNT(*)`가 `NULL`로 채운 줄을 셌다 | 오른쪽 테이블의 기본 키로 `COUNT(l.id)` |
| 결과 순서가 실행마다, 데이터베이스마다 다르다 | `ORDER BY`를 빼먹었다 | 순서가 중요하면 항상 `ORDER BY` |

두 번째 줄의 문구는 실제로 실행해서 얻었다.

```python
try:
    con.execute("SELECT * FROM members WHERE name = ?", ("민지"))
except sqlite3.ProgrammingError as e:
    print(e)
```

```output
Incorrect number of bindings supplied. The current statement uses 1, and there are 2 supplied.
```
`("민지")`는 괄호를 친 문자열일 뿐 튜플이 아니다. `sqlite3`은 이것을 글자 두 개짜리 시퀀스로 받아 값이 두 개라고 판단했다.

[문제 노트북](/notebooks/cs/문제/ch20_관계_모델과_SQL.ipynb)에서는 이 장의 세 테이블에 책과 대출을 더하고 질의를 직접 쓴다. 다 풀면 [해설 노트북](/notebooks/cs/해설/ch20_관계_모델과_SQL.ipynb)과 비교한다. 21장에서는 같은 질의를 행이 수만 개일 때 빠르게 하는 인덱스와, 여러 문장을 한 덩어리로 묶는 트랜잭션을 본다.

::quiz{id="ch20-i09"}

## 20-11. 공식 문서와 참고 자료

- Python 3.12 문서, sqlite3 — DB-API 2.0 interface for SQLite databases: <https://docs.python.org/3.12/library/sqlite3.html>
- SQLite, SELECT(ORDER BY가 없을 때의 순서, LEFT JOIN, GROUP BY, HAVING): <https://www.sqlite.org/lang_select.html>
- SQLite, CREATE TABLE(PRIMARY KEY, UNIQUE, NOT NULL, CHECK): <https://www.sqlite.org/lang_createtable.html>
- SQLite, Foreign Key Support(`PRAGMA foreign_keys`): <https://www.sqlite.org/foreignkeys.html>
- SQLite, PRAGMA Statements(`foreign_keys`는 트랜잭션 안에서 효과가 없다): <https://www.sqlite.org/pragma.html>
- SQLite, Datatypes In SQLite(기본 비교 방식 BINARY): <https://www.sqlite.org/datatype3.html>
- SQLite, SQL Language Expressions(`IS`, `NULL`이 섞인 연산): <https://www.sqlite.org/lang_expr.html>
- IBM Db2 문서, Normalization in database design: <https://www.ibm.com/docs/en/SSEPEK_13.0.0/intro/src/tpc/db2z_normalizationtoavoidredundancy.html>
- 이 장의 회원·책·대출 데이터는 설명을 위해 만든 것이다.
