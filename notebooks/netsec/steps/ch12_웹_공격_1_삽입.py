CELLS = [
    ("md", """# 12장 실습 · 웹 공격 1: 삽입

12장에서 본 대책을 함수로 만든다. 매개변수화 질의, 허용 목록, 셸 없는 인자 목록, 출력 인코딩, 접근 로그 검사를 차례로 연습한다. 실험망이나 Docker는 쓰지 않는다. 표준 라이브러리만 쓰고 네트워크에 접속하지 않는다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """import html
import re
import sqlite3
from urllib.parse import parse_qsl, urlsplit

con = sqlite3.connect(':memory:')
con.executescript('''
CREATE TABLE memos (owner TEXT, title TEXT);
INSERT INTO memos VALUES ('alice', '장보기 목록'), ('alice', '회의 메모'), ('bob', '급여 명세'), ('O''Brien', '여행 계획');
''')
ATTACK = "alice' OR '1'='1"
print('준비 완료:', con.execute('SELECT COUNT(*) FROM memos').fetchone()[0], '행')"""),
    ("md", """## 1. 매개변수화 질의로 메모 찾기

주인 이름 `owner`를 받아 그 사람의 메모 제목 목록을 돌려주는 `find_titles(owner)`를 만든다. 질의 문자열에 `owner`를 이어 붙이지 말고, 자리표시자 `?`와 튜플로 넘긴다(12-4절).

<details><summary>힌트</summary>

`con.execute("SELECT title FROM memos WHERE owner = ?", (owner,))`의 각 행은 `('제목',)` 꼴의 튜플이다. 첫 칸만 모은다. 값이 하나여도 `(owner,)`처럼 쉼표를 붙인다.

</details>"""),
    ("todo", """def find_titles(owner):
    return ...""", """def find_titles(owner):
    rows = con.execute("SELECT title FROM memos WHERE owner = ?", (owner,))
    return [r[0] for r in rows]"""),
    ("run", """assert find_titles('alice') == ['장보기 목록', '회의 메모']
assert find_titles(ATTACK) == [], '삽입 입력이 행을 돌려줬다. 이어 붙이지 않았는지 확인한다'
assert find_titles("O'Brien") == ['여행 계획']
print('통과')"""),
    ("sol", """값은 `execute`의 둘째 인수로 따로 넘긴다. 그러면 12-6절의 공격 입력도, 작은따옴표가 든 정상 이름 `O'Brien`도 글자 그대로 비교된다. f-문자열로 이어 붙이면 공격 입력은 4행을 모두 돌려주고 `O'Brien`은 문법 오류를 낸다."""),
    ("md", """## 2. 정렬할 열 이름을 허용 목록으로 고르기

`sorted_titles(owner, column)`은 주인의 메모를 `column` 열 기준으로 정렬해 제목 목록을 돌려준다. 자리표시자는 열 이름을 대신할 수 없으므로(12-4절), `column`은 허용 목록 `SORTABLE` 안에 있을 때만 질의에 넣는다. 목록 밖이면 질의를 실행하기 전에 `ValueError`를 일으킨다. 정렬은 `ORDER BY 열` 구문으로 한다.

<details><summary>힌트</summary>

`if column not in SORTABLE: raise ValueError(column)`로 먼저 거절한다. 그다음 `f"SELECT title FROM memos WHERE owner = ? ORDER BY {column}"`처럼 이름만 끼우고, 값은 여전히 `?`로 넘긴다.

</details>"""),
    ("todo", """SORTABLE = {'owner', 'title'}

def sorted_titles(owner, column):
    ...""", """SORTABLE = {'owner', 'title'}

def sorted_titles(owner, column):
    if column not in SORTABLE:
        raise ValueError(f'허용하지 않는 열: {column!r}')
    rows = con.execute(f"SELECT title FROM memos WHERE owner = ? ORDER BY {column}", (owner,))
    return [r[0] for r in rows]"""),
    ("run", """assert sorted_titles('alice', 'title') == sorted(['장보기 목록', '회의 메모'])
for bad in ['title; DROP TABLE memos', 'title DESC', '']:
    try:
        sorted_titles('alice', bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f'{bad!r}를 거절하지 않았다')
assert con.execute('SELECT COUNT(*) FROM memos').fetchone()[0] == 4
print('통과')"""),
    ("sol", """정해 둔 이름만 받고 나머지를 모두 거절하는 것이 허용 목록이다. `DESC`처럼 그럴듯한 입력도 목록에 없으면 거절한다. 내림차순이 필요하면 `{'title': 'title', 'title_desc': 'title DESC'}`처럼 프로그램이 정한 문장 조각에 사용자의 선택을 짝지어 둔다."""),
    ("md", """## 3. 파일 이름 검사와 인자 목록 만들기

`wc_argv(name)`은 `name`이 소문자·숫자·밑줄로 된 1~20글자 이름에 `.txt`가 붙은 꼴일 때만 `['wc', '-l', name]`을 돌려준다. 그 밖에는 `ValueError`를 일으킨다. 셸을 거치지 않는 인자 목록도 `../` 같은 경로는 막지 못하므로 이름을 먼저 검사한다(12-7절).

<details><summary>힌트</summary>

`re.fullmatch(r'[a-z0-9_]{1,20}\\.txt', name)`이 `None`이면 거절한다. `fullmatch`는 문자열 전체가 꼴에 맞아야 한다.

</details>"""),
    ("todo", """def wc_argv(name):
    ...""", """def wc_argv(name):
    if re.fullmatch(r'[a-z0-9_]{1,20}\\.txt', name) is None:
        raise ValueError(f'허용하지 않는 파일 이름: {name!r}')
    return ['wc', '-l', name]"""),
    ("run", """assert wc_argv('report.txt') == ['wc', '-l', 'report.txt']
for bad in ['report.txt; id', '../etc/passwd', 'report.txt\\n', 'a' * 21 + '.txt', 'Report.TXT', '.txt']:
    try:
        wc_argv(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f'{bad!r}를 거절하지 않았다')
print('통과')"""),
    ("sol", """`re.match`나 `re.search`를 쓰면 `report.txt; id`처럼 뒤에 글자가 더 붙은 입력이 통과할 수 있다. 문자열 전체를 검사하는 `fullmatch`를 쓴다. 줄 수를 세는 것이 목적이라면 12-7절처럼 `wc`를 부르지 않고 Python으로 파일을 읽는 편이 더 낫다."""),
    ("md", """## 4. 댓글 목록을 HTML로 내보내기

`render_board(comments)`는 댓글 목록을 받아 `<ul>\\n<li>댓글</li>\\n...</ul>\\n` 꼴의 HTML 문자열을 돌려준다. 각 댓글은 HTML에 넣는 순간 `html.escape`로 인코딩한다(12-8절).

<details><summary>힌트</summary>

`''.join(f'<li>{html.escape(c)}</li>\\n' for c in comments)`로 항목을 만들고 앞뒤에 `<ul>\\n`과 `</ul>\\n`을 붙인다.

</details>"""),
    ("todo", """def render_board(comments):
    return ...""", """def render_board(comments):
    items = ''.join(f'<li>{html.escape(c)}</li>\\n' for c in comments)
    return f'<ul>\\n{items}</ul>\\n'"""),
    ("run", """out = render_board(['좋은 글<script>alert(2)</script>', 'Tom & Jerry'])
assert out == '<ul>\\n<li>좋은 글&lt;script&gt;alert(2)&lt;/script&gt;</li>\\n<li>Tom &amp; Jerry</li>\\n</ul>\\n', out
assert render_board([]) == '<ul>\\n</ul>\\n'
assert '<script>' not in render_board(['<script>'])
print('통과')"""),
    ("sol", """저장할 때가 아니라 내보낼 때 인코딩한다. 저장할 때 바꾸면 같은 댓글을 JSON이나 텍스트로 내보낼 때 `&lt;` 같은 글자가 그대로 보이고, 다른 경로로 들어온 데이터는 여전히 인코딩되지 않는다."""),
    ("md", """## 5. 속성 값에 넣을 때의 인코딩

`render_input(value)`는 `<input name="q" value="...">`를 돌려준다. 값이 큰따옴표로 감싼 속성 안에 들어가므로, 따옴표까지 바꾸는 인코딩을 쓴다. 12-8절에서 `quote=False`로는 큰따옴표가 속성을 닫는 것을 봤다.

<details><summary>힌트</summary>

`html.escape(value)`의 `quote` 기본값은 참이다. `quote=False`를 주지 않으면 된다.

</details>"""),
    ("todo", """def render_input(value):
    return ...""", """def render_input(value):
    return f'<input name="q" value="{html.escape(value)}">'"""),
    ("run", """got = render_input('kim" class="admin')
assert got == '<input name="q" value="kim&quot; class=&quot;admin">', got
assert render_input("it's") == '<input name="q" value="it&#x27;s">'
assert got.count('"') == 4, '속성을 감싼 큰따옴표 4개만 남아야 한다'
print('통과')"""),
    ("sol", """`quote=False`면 큰따옴표가 그대로 남아 `value` 속성이 닫히고 `class="admin"`이라는 새 속성이 생긴다. HTML 본문과 속성은 다른 자리이고, 자리마다 알맞은 인코딩이 다르다. JavaScript나 URL 안에 넣는 값은 `html.escape`로도 부족하다는 점도 기억한다."""),
    ("md", """## 6. 접근 로그에서 의심 요청 고르기

`suspicious(line)`은 12-9절 꼴의 접근 로그 한 줄을 받아, 질의 문자열의 값 가운데 의심 문자 `SUSPECT`가 하나라도 든 것이 있으면 True를 돌려준다. 퍼센트 인코딩을 먼저 풀어야 한다.

<details><summary>힌트</summary>

`line.split('"')[1]`이 `GET /경로?질의 HTTP/1.1`이다. 두 번째 칸이 경로다. `parse_qsl(urlsplit(path).query)`가 `(이름, 값)` 쌍을 인코딩을 푼 채로 돌려준다.

</details>"""),
    ("todo", """SUSPECT = set("'\\";<>|&`$")

def suspicious(line):
    ...""", """SUSPECT = set("'\\";<>|&`$")

def suspicious(line):
    path = line.split('"')[1].split()[1]
    return any(set(value) & SUSPECT for _, value in parse_qsl(urlsplit(path).query))"""),
    ("run", """LOG = [
    ('10.77.12.4 "GET /memos?owner=alice HTTP/1.1" 200 -', False),
    ('10.77.12.4 "GET /memos?owner=alice%27+OR+%271%27%3d%271 HTTP/1.1" 200 -', True),
    ('10.77.12.4 "GET /lines?name=report.txt%3b+id HTTP/1.1" 200 -', True),
    ('10.77.12.4 "GET /search?q=%3cscript%3ealert%281%29%3c%2fscript%3e HTTP/1.1" 200 -', True),
    ('10.77.12.4 "POST /comment HTTP/1.1" 200 -', False),
    ('10.77.12.4 "GET /search?q=%ED%8E%9C HTTP/1.1" 200 -', False),
]
for line, want in LOG:
    assert suspicious(line) is want, line
print('통과')"""),
    ("sol", """`%27`을 풀지 않고 `'`를 찾으면 둘째 줄을 놓친다. `POST /comment`는 본문이 로그에 없으므로 False다. 이 검사기가 저장형 XSS를 못 찾는 이유이고, 같은 검사기는 정상 이름 `O'Brien`도 의심 요청으로 고른다. 탐지는 방어를 대신하지 않는다."""),
]
