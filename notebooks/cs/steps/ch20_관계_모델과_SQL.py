CELLS = [
    ("md", """# 20장 실습 · 동아리 도서 대출 데이터베이스

원고 20-3절의 세 테이블(members, books, loans)을 메모리에 만들고 질의를 직접 쓴다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 다시 시작해 처음부터 모두 실행한다. Python 3.12 표준 라이브러리의 `sqlite3`만 쓴다."""),
    ("run", """import sqlite3

def make_db():
    con = sqlite3.connect(":memory:", autocommit=True)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript('''
    CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT NOT NULL, dept TEXT NOT NULL);
    CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT NOT NULL UNIQUE, author TEXT NOT NULL);
    CREATE TABLE loans (id INTEGER PRIMARY KEY,
                        member_id INTEGER NOT NULL REFERENCES members(id),
                        book_id INTEGER NOT NULL REFERENCES books(id),
                        day TEXT NOT NULL, returned TEXT);
    INSERT INTO members VALUES (1, '민지', '물리'), (2, '도윤', '화학'), (3, '서아', '물리'), (4, '하준', '수학');
    INSERT INTO books VALUES (10, '파이썬 입문', '정한결'), (11, '자료 구조', '오세린'),
                             (12, '운영체제', '한도현'), (13, '컴퓨터 구조', '윤가람');
    INSERT INTO loans VALUES (1, 1, 10, '2026-03-02', '2026-03-04'), (2, 1, 11, '2026-03-05', NULL),
                             (3, 2, 10, '2026-03-06', NULL), (4, 3, 12, '2026-03-09', '2026-03-12');
    ''')
    return con

con = make_db()
print(con.execute("SELECT COUNT(*) FROM loans").fetchone()[0])"""),
    ("md", """## 1. 아직 반납하지 않은 대출

반납일 `returned`가 비어 있는 대출의 `id`를 작은 번호부터 고르는 SQL 문장을 문자열로 쓴다.

<details><summary>힌트</summary>

값이 없는지 물을 때는 `= NULL`이 아니라 `IS NULL`을 쓴다. 순서가 필요하면 `ORDER BY`를 붙인다.

</details>"""),
    ("todo", """SQL_OPEN = ...""", """SQL_OPEN = "SELECT id FROM loans WHERE returned IS NULL ORDER BY id\""""),
    ("run", """assert con.execute(SQL_OPEN).fetchall() == [(2,), (3,)]
print('통과')"""),
    ("sol", """`returned = NULL`은 언제나 NULL이 되어 한 줄도 고르지 못한다. `IS NULL`이 답이고, 두 줄 이상이므로 `ORDER BY id`로 순서를 정한다."""),
    ("md", """## 2. 누가 무슨 책을 빌렸나

loans, members, books를 이어 `(회원 이름, 책 제목)`을 대출 번호 순으로 내는 SQL 문장을 쓴다.

<details><summary>힌트</summary>

`loans AS l JOIN members AS m ON m.id = l.member_id`에 books를 한 번 더 `JOIN`한다.

</details>"""),
    ("todo", """SQL_WHO = ...""", """SQL_WHO = '''
SELECT m.name, b.title
FROM loans AS l
JOIN members AS m ON m.id = l.member_id
JOIN books AS b ON b.id = l.book_id
ORDER BY l.id
'''"""),
    ("run", """assert con.execute(SQL_WHO).fetchall() == [('민지', '파이썬 입문'), ('민지', '자료 구조'), ('도윤', '파이썬 입문'), ('서아', '운영체제')]
print('통과')"""),
    ("sol", """대출마다 회원과 책이 하나씩 있으므로 내부 조인 결과는 대출 수와 같은 4줄이다."""),
    ("md", """## 3. 대출 0건인 회원도 세기

회원마다 `(이름, 대출 건수)`를 회원 번호 순으로 낸다. 대출이 없는 하준도 0으로 나와야 한다.

<details><summary>힌트</summary>

`LEFT JOIN`으로 하준을 남기고, `COUNT(*)`가 아니라 오른쪽 테이블의 열을 센다.

</details>"""),
    ("todo", """SQL_COUNT = ...""", """SQL_COUNT = '''
SELECT m.name, COUNT(l.id)
FROM members AS m
LEFT JOIN loans AS l ON l.member_id = m.id
GROUP BY m.id
ORDER BY m.id
'''"""),
    ("run", """assert con.execute(SQL_COUNT).fetchall() == [('민지', 2), ('도윤', 1), ('서아', 1), ('하준', 0)]
print('통과')"""),
    ("sol", """외부 조인은 하준에게 NULL로 채운 한 줄을 만든다. `COUNT(*)`는 그 줄을 세어 1이 되고, `COUNT(l.id)`는 NULL을 세지 않아 0이 된다."""),
    ("md", """## 4. 두 권 이상 빌린 학과

학과마다 대출 건수를 세고, 두 건 이상인 학과의 `(학과, 건수)`만 학과 이름 순으로 낸다.

<details><summary>힌트</summary>

묶은 뒤의 조건은 `WHERE`가 아니라 `HAVING`에 쓴다.

</details>"""),
    ("todo", """SQL_DEPT = ...""", """SQL_DEPT = '''
SELECT m.dept, COUNT(*)
FROM loans AS l JOIN members AS m ON m.id = l.member_id
GROUP BY m.dept
HAVING COUNT(*) >= 2
ORDER BY m.dept
'''"""),
    ("run", """assert con.execute(SQL_DEPT).fetchall() == [('물리', 3)]
print('통과')"""),
    ("sol", """물리학과는 민지 2건과 서아 1건으로 3건, 화학과는 1건이다. 수학과의 하준은 대출이 없어 내부 조인에서 빠진다."""),
    ("md", """## 5. 함수 종속 확인하기

행 목록 `rows`(딕셔너리의 리스트)에서 열 목록 `x`의 값이 같은 두 행이 언제나 열 `y`의 값도 같으면 `True`를 돌려주는 `holds(rows, x, y)`를 만든다.

<details><summary>힌트</summary>

`x`의 값들을 튜플로 묶어 딕셔너리의 키로 쓰고, 처음 본 `y` 값과 다르면 바로 `False`를 돌려준다.

</details>"""),
    ("todo", """def holds(rows, x, y):
    ...""", """def holds(rows, x, y):
    seen = {}
    for r in rows:
        key = tuple(r[c] for c in x)
        if seen.setdefault(key, r[y]) != r[y]:
            return False
    return True"""),
    ("run", """rows = [dict(zip(("member", "dept", "title"), r)) for r in con.execute('''
    SELECT m.name, m.dept, b.title FROM loans AS l
    JOIN members AS m ON m.id = l.member_id JOIN books AS b ON b.id = l.book_id''')]
assert holds(rows, ["member"], "dept") is True
assert holds(rows, ["member"], "title") is False
assert holds(rows, ["dept"], "member") is False
assert holds([], ["a"], "b") is True
print('통과')"""),
    ("sol", """민지가 두 권을 빌렸으므로 member → title은 성립하지 않는다. 행이 하나도 없으면 반례도 없으므로 `True`다. 행으로 확인한 결과는 반례가 없다는 뜻일 뿐, 업무 규칙이 그렇다는 증명은 아니다."""),
    ("md", """## 6. 이름으로 안전하게 찾기

회원 이름을 받아 그 회원의 대출 건수를 돌려주는 `count_loans(con, name)`을 만든다. 입력을 SQL 문자열에 이어 붙이지 말고 `?` 자리표시자로 넘긴다.

<details><summary>힌트</summary>

값이 하나여도 `(name,)`처럼 쉼표를 붙인 튜플로 넘긴다.

</details>"""),
    ("todo", """def count_loans(con, name):
    ...""", """def count_loans(con, name):
    sql = '''SELECT COUNT(*) FROM loans AS l JOIN members AS m ON m.id = l.member_id
             WHERE m.name = ?'''
    return con.execute(sql, (name,)).fetchone()[0]"""),
    ("run", """assert count_loans(con, "민지") == 2 and count_loans(con, "하준") == 0
assert count_loans(con, "x' OR '1'='1") == 0
print('통과')"""),
    ("sol", """이어 붙이면 마지막 입력이 언제나 참인 조건이 되어 4가 나온다. 자리표시자로 넘기면 입력 전체가 이름 하나로 쓰이므로 일치하는 회원이 없다."""),
    ("md", """## 7. 제약이 거부한 대출

대출 한 건 `(id, member_id, book_id, day)`를 넣어 보고, 들어가면 `True`, 제약 때문에 거부되면 `False`를 돌려주는 `try_loan(con, row)`를 만든다. 이 연결은 외래 키 검사가 켜져 있다.

<details><summary>힌트</summary>

제약 위반은 `sqlite3.IntegrityError`로 온다. 반납일 열에는 `NULL`을 넣는다.

</details>"""),
    ("todo", """def try_loan(con, row):
    ...""", """def try_loan(con, row):
    try:
        con.execute("INSERT INTO loans VALUES (?, ?, ?, ?, NULL)", row)
        return True
    except sqlite3.IntegrityError:
        return False"""),
    ("run", """c2 = make_db()
assert try_loan(c2, (5, 4, 13, '2026-03-20')) is True
assert try_loan(c2, (6, 99, 10, '2026-03-21')) is False
assert try_loan(c2, (5, 1, 10, '2026-03-22')) is False
assert c2.execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 5
print('통과')"""),
    ("sol", """99번 회원은 없어서 외래 키 검사에 걸리고, 5번 대출은 이미 있어서 기본 키 중복에 걸린다. `make_db()`가 연결을 연 직후 트랜잭션 밖에서 `PRAGMA foreign_keys = ON`을 실행했기 때문에 검사가 동작한다."""),
]
