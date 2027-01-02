CELLS = [
    ("md", """# 4장 실습 · C4 모형 검사와 ADR 검사

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 그림은 본문 4-3·4-4절처럼 Python 자료 구조로 적는다. 상자는 `Element`, 선은 `Relation`이다. 선 번호는 1부터 센다."""),
    ("run", """from dataclasses import dataclass

@dataclass(frozen=True)
class Element:
    name: str
    kind: str
    description: str
    technology: str = ""

@dataclass(frozen=True)
class Relation:
    source: str
    target: str
    label: str
    technology: str = ""

CONTEXT_ELEMENTS = [
    Element("고객", "사람", "책을 찾고 사는 사람"),
    Element("책방 직원", "사람", "책과 재고를 맡는 직원"),
    Element("책방 주문 서비스", "소프트웨어 시스템", "기능 여섯을 제공한다"),
    Element("결제 시스템", "바깥 소프트웨어 시스템", "결제를 승인하는 척한다(가짜)"),
    Element("배송 시스템", "바깥 소프트웨어 시스템", "배송을 받고 상태를 알린다(가짜)"),
]
CONTEXT_RELATIONS = [
    Relation("고객", "책방 주문 서비스", "책을 찾고 주문하고 배송 알림을 본다"),
    Relation("책방 직원", "책방 주문 서비스", "책 정보와 재고를 관리한다"),
    Relation("책방 주문 서비스", "결제 시스템", "결제를 요청한다"),
    Relation("책방 주문 서비스", "배송 시스템", "배송을 요청한다"),
    Relation("배송 시스템", "책방 주문 서비스", "배송 상태를 알려 준다"),
]
CONTAINER_ELEMENTS = CONTEXT_ELEMENTS[:2] + [
    Element("웹 앱", "컨테이너", "기능 여섯을 한 프로세스에서 처리한다", "Python 웹 애플리케이션"),
    Element("데이터베이스", "컨테이너", "책·재고·장바구니·주문을 저장한다", "관계형 DB"),
] + CONTEXT_ELEMENTS[3:]
CONTAINER_RELATIONS = [
    Relation("고객", "웹 앱", "책을 찾고 주문하고 배송 알림을 본다", "HTTPS"),
    Relation("책방 직원", "웹 앱", "책 정보와 재고를 관리한다", "HTTPS"),
    Relation("웹 앱", "데이터베이스", "책·재고·주문을 읽고 쓴다", "SQL"),
    Relation("웹 앱", "결제 시스템", "결제를 요청한다", "HTTPS, JSON"),
    Relation("웹 앱", "배송 시스템", "배송을 요청한다", "HTTPS, JSON"),
    Relation("배송 시스템", "웹 앱", "배송 상태를 알려 준다", "HTTPS, JSON"),
]
PARENT = {"웹 앱": "책방 주문 서비스", "데이터베이스": "책방 주문 서비스"}
print('준비 완료')"""),
    ("md", """## 1. 한 상자에 닿는 선

관계 목록과 상자 이름을 받아, 그 상자가 한쪽 끝인 선을 목록 순서대로 `(출발, 도착)` 쌍의 리스트로 돌려준다.

<details><summary>힌트</summary>

`r.source == name or r.target == name`인 선만 고른다.

</details>"""),
    ("todo", """def touching(relations, name):
    return ...""", """def touching(relations, name):
    return [(r.source, r.target) for r in relations if name in (r.source, r.target)]"""),
    ("run", """assert touching(CONTEXT_RELATIONS, "배송 시스템") == [("책방 주문 서비스", "배송 시스템"), ("배송 시스템", "책방 주문 서비스")]
assert touching(CONTAINER_RELATIONS, "데이터베이스") == [("웹 앱", "데이터베이스")]
assert len(touching(CONTAINER_RELATIONS, "웹 앱")) == 6 and touching(CONTEXT_RELATIONS, "없는 상자") == []
print('통과')"""),
    ("sol", """배송 시스템은 두 번 나온다. 요청과 알림이 방향이 다른 두 관계이기 때문이다. 양쪽 화살촉 선 하나로 그리면 이 구분이 사라진다."""),
    ("md", """## 2. 한 수준 줄이기

컨테이너 관계 목록과 `PARENT`(컨테이너 → 시스템)를 받아, 양 끝을 부모 이름으로 바꾼 `(출발, 도착)` 쌍을 처음 나온 순서대로 중복 없이 돌려준다. 양 끝이 같아진 쌍(시스템 안의 선)은 뺀다.

<details><summary>힌트</summary>

`parent.get(이름, 이름)`은 부모가 없으면 이름 그대로를 준다. 리스트에 이미 있는지 `in`으로 확인하면 순서가 지켜진다.

</details>"""),
    ("todo", """def zoom_out(relations, parent):
    return ...""", """def zoom_out(relations, parent):
    pairs = []
    for r in relations:
        s = parent.get(r.source, r.source)
        t = parent.get(r.target, r.target)
        if s != t and (s, t) not in pairs:
            pairs.append((s, t))
    return pairs"""),
    ("run", """ctx = [(r.source, r.target) for r in CONTEXT_RELATIONS]
assert zoom_out(CONTAINER_RELATIONS, PARENT) == ctx
twice = CONTAINER_RELATIONS + [Relation("데이터베이스", "결제 시스템", "정산 자료를 보낸다", "CSV")]
assert zoom_out(twice, PARENT) == ctx
assert zoom_out([Relation("웹 앱", "데이터베이스", "읽고 쓴다", "SQL")], PARENT) == []
print('통과')"""),
    ("sol", """데이터베이스에서 결제 시스템으로 가는 선을 더해도 접으면 "책방 주문 서비스 → 결제 시스템"과 같은 쌍이라 맥락도는 그대로다. 컨테이너도가 맥락도에 없는 바깥 상자를 가리킬 때만 쌍이 새로 생긴다."""),
    ("md", """## 3. 정의 안 된 상자와 이름 없는 선

상자 목록과 관계 목록을 받아 문제 문자열의 리스트를 돌려준다. 선마다(번호 i는 1부터) 출발, 도착 순으로 정의되지 않은 끝이 있으면 `"정의 안 된 상자: {이름} (선 {i})"`를, 그다음 이름이 비었거나 공백뿐이면 `"이름 없는 선: 선 {i}"`를 더한다.

<details><summary>힌트</summary>

상자 이름 목록을 먼저 만든다. 이름 검사는 `r.label.strip()`이 빈 문자열인지 본다.

</details>"""),
    ("todo", """def find_problems(elements, relations):
    return ...""", """def find_problems(elements, relations):
    names = [e.name for e in elements]
    problems = []
    for i, r in enumerate(relations, 1):
        for end in (r.source, r.target):
            if end not in names:
                problems.append(f"정의 안 된 상자: {end} (선 {i})")
        if not r.label.strip():
            problems.append(f"이름 없는 선: 선 {i}")
    return problems"""),
    ("run", """assert find_problems(CONTAINER_ELEMENTS, CONTAINER_RELATIONS) == []
bad = [Relation("웹 앱", "메일 서버", "  ", "SMTP"), Relation("큐", "웹 앱", "주문 이벤트를 넘긴다")]
assert find_problems(CONTAINER_ELEMENTS, bad) == ["정의 안 된 상자: 메일 서버 (선 1)", "이름 없는 선: 선 1", "정의 안 된 상자: 큐 (선 2)"]
print('통과')"""),
    ("sol", """정의 안 된 상자는 그림에 그렸지만 모형에 적지 않은 상자이거나 이름을 잘못 적은 것이다. 공백만 있는 이름도 이름이 없는 것으로 본다."""),
    ("md", """## 4. 기술이 빠진 선

컨테이너에 닿는 선(한쪽 끝이라도 종류가 `"컨테이너"`인 선)에 기술이 비어 있으면 그 선 번호(1부터)를 모은 리스트를 돌려준다. 이 규칙은 본문 4-5절의 과목 규칙이다.

<details><summary>힌트</summary>

`{e.name: e.kind for e in elements}`로 종류를 찾는다. 정의 안 된 상자는 종류가 없으므로 `.get`을 쓴다.

</details>"""),
    ("todo", """def missing_technology(elements, relations):
    return ...""", """def missing_technology(elements, relations):
    kinds = {e.name: e.kind for e in elements}
    out = []
    for i, r in enumerate(relations, 1):
        if "컨테이너" in (kinds.get(r.source), kinds.get(r.target)) and not r.technology.strip():
            out.append(i)
    return out"""),
    ("run", """assert missing_technology(CONTAINER_ELEMENTS, CONTAINER_RELATIONS) == []
assert missing_technology(CONTEXT_ELEMENTS, CONTEXT_RELATIONS) == []
rels = [Relation("웹 앱", "데이터베이스", "읽고 쓴다"), Relation("고객", "책방 직원", "문의한다"), Relation("결제 시스템", "웹 앱", "결과를 알린다", " ")]
assert missing_technology(CONTAINER_ELEMENTS, rels) == [1, 3]
print('통과')"""),
    ("sol", """맥락도에는 컨테이너가 없으므로 기술이 없어도 문제가 아니다. 사람끼리의 선도 이 규칙의 대상이 아니다."""),
    ("md", """## 5. ADR 필수 항목

ADR 글을 받아, `REQUIRED` 가운데 항목이 없거나 내용이 빈 것을 `REQUIRED` 순서대로 돌려준다. 제목 줄은 `# `, 항목 줄은 `## `로 시작한다. 아래 `parse_adr`를 써도 된다.

<details><summary>힌트</summary>

`parse_adr(text)[1]`은 항목 이름 → 내용(줄을 이은 문자열) 사전이다. 없는 항목은 `.get`이 `None`을 준다.

</details>"""),
    ("run", """REQUIRED = ["상태", "맥락", "결정", "검토한 대안", "결과"]

def parse_adr(text):
    title, sections, current = "", {}, None
    for line in text.strip().splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
        elif current is not None and line.strip():
            sections[current].append(line.strip())
    return title, {k: " ".join(v) for k, v in sections.items()}
print('준비 완료')"""),
    ("todo", """def missing_sections(text):
    return ...""", """def missing_sections(text):
    sec = parse_adr(text)[1]
    return [name for name in REQUIRED if not sec.get(name)]"""),
    ("run", """full = "# ADR-0009: 예\\n## 상태\\n채택\\n## 맥락\\n가\\n## 결정\\n나\\n## 검토한 대안\\n다\\n## 결과\\n라\\n"
assert missing_sections(full) == []
nygard_only = "# ADR-0010: 원글 항목만\\n## 상태\\n제안\\n## 맥락\\n가\\n## 결정\\n나\\n## 결과\\n라\\n"
assert missing_sections(nygard_only) == ["검토한 대안"]
assert missing_sections("# 제목만\\n## 결과\\n\\n") == REQUIRED
print('통과')"""),
    ("sol", """원글의 항목만 갖춘 기록은 이 과목의 양식에서 검토한 대안이 빠진 것으로 나온다. 항목 제목만 있고 내용이 없는 것도 빈 항목이다."""),
    ("md", """## 6. 대체 사슬과 지금 유효한 기록

기록 모음(사전 리스트)과 번호를 받아 `(사슬, 유효한 번호)`를 돌려준다. 사슬은 그 번호에서 시작해 상태가 `"대체"`인 동안 `superseded_by`를 따라간 번호 리스트다. 사슬 끝의 상태가 `"채택"`이면 그 번호가 유효한 번호이고, 그렇지 않으면(폐기·제안) `None`이다.

<details><summary>힌트</summary>

번호 → 기록 사전을 먼저 만든다. 사슬의 마지막 기록을 보고 계속 갈지 정한다.

</details>"""),
    ("todo", """def resolve(log, adr_id):
    return ...""", """def resolve(log, adr_id):
    by_id = {a["id"]: a for a in log}
    chain = [adr_id]
    while by_id[chain[-1]]["status"] == "대체":
        chain.append(by_id[chain[-1]]["superseded_by"])
    last = by_id[chain[-1]]
    return chain, (last["id"] if last["status"] == "채택" else None)"""),
    ("run", """# 설명용 모음이라 과목의 실제 기록(ADR-0001, ADR-0002, …)과 겹치지 않게 900번대를 쓴다.
log = [
    {"id": "ADR-0911", "status": "채택"},
    {"id": "ADR-0912", "status": "대체", "superseded_by": "ADR-0913"},
    {"id": "ADR-0913", "status": "대체", "superseded_by": "ADR-0915"},
    {"id": "ADR-0914", "status": "폐기"},
    {"id": "ADR-0915", "status": "채택"},
]
assert resolve(log, "ADR-0912") == (["ADR-0912", "ADR-0913", "ADR-0915"], "ADR-0915")
assert resolve(log, "ADR-0911") == (["ADR-0911"], "ADR-0911")
assert resolve(log, "ADR-0914") == (["ADR-0914"], None)
print('통과')"""),
    ("sol", """대체된 기록은 지우지 않으므로 사슬을 따라가면 결정이 어떻게 바뀌었는지가 순서대로 보인다. 이 과목에서 폐기는 대신할 결정 없이 더는 따르지 않는 기록이므로 유효한 번호가 없다. 원글은 폐기와 대체를 나누지 않으므로 이 구분은 과목의 정의다(본문 4-6절)."""),
    ("md", """## 7. ADR-0002 쓰기

본문 4-8절의 과제대로 `ADR-0002: 배송 상태는 배송 시스템이 알려 준다`를 이 과목의 양식(제목, 상태, 맥락, 결정, 검토한 대안, 결과)으로 적는다. 아래 준비 셀의 `check_adr`는 본문 4-6절과 같다. 상태 칸은 쌍점 앞 첫 낱말로 읽으므로 `"대체: ADR-0903"`도 받아들인다.

<details><summary>힌트</summary>

각 `...`를 지우고 내용을 적는다. 맥락에는 배송 알림 기능과 배송 시스템이 가짜라는 사실을, 검토한 대안에는 "정해진 간격으로 묻는다"를, 결과에는 알림이 오지 않을 때 놓치는 것과 알림을 받을 주소를 바깥에 열어야 한다는 점을 적는다.

</details>"""),
    ("run", """STATUSES = ("제안", "채택", "폐기", "대체")

def status_word(status):
    words = status.replace(":", " ").split()
    return words[0] if words else ""

def check_adr(text):
    title, sec = parse_adr(text)
    problems = []
    if not title.startswith("ADR-"):
        problems.append("제목에 번호가 없다")
    for name in REQUIRED:
        if not sec.get(name):
            problems.append(f"빈 항목: {name}")
    status = sec.get("상태", "")
    word = status_word(status)
    if status and word not in STATUSES:
        problems.append(f"알 수 없는 상태: {status}")
    if word == "대체" and "ADR-" not in status:
        problems.append("대체한 기록의 번호가 없다")
    return problems

body = "## 맥락\\n가\\n## 결정\\n나\\n## 검토한 대안\\n다\\n## 결과\\n라"
assert check_adr(f"# ADR-0902: 예\\n## 상태\\n대체: ADR-0903\\n{body}") == []
assert check_adr(f"# ADR-0902: 예\\n## 상태\\n대체\\n{body}") == ["대체한 기록의 번호가 없다"]
print('준비 완료')"""),
    ("todo", """ADR_0002 = \"\"\"
# ADR-0002: 배송 상태는 배송 시스템이 알려 준다
## 상태
...
## 맥락
...
## 결정
...
## 검토한 대안
...
## 결과
...
\"\"\"""", """ADR_0002 = \"\"\"
# ADR-0002: 배송 상태는 배송 시스템이 알려 준다
## 상태
채택
## 맥락
책방 주문 서비스는 배송 알림 기능으로 고객에게 배송 상태를 보여 준다.
배송 시스템은 실제 회사에 연결하지 않는 가짜이고, 배송 상태가 바뀐 것은 배송 시스템이 먼저 안다.
## 결정
배송 상태가 바뀌면 배송 시스템이 책방 주문 서비스에 알려 준다.
## 검토한 대안
정해진 간격으로 묻는다: 상태가 그대로여도 요청이 오가고, 묻는 간격만큼 알림이 늦어진다.
## 결과
좋아지는 것: 상태가 바뀌면 바로 알고, 바뀌지 않을 때는 요청이 없다.
나빠지는 것: 알림이 오지 않으면 책방 서비스는 상태가 바뀐 것을 놓친다.
나빠지는 것: 알림을 받을 주소를 바깥에 열어야 한다.
다시 볼 신호: 알림을 놓친 주문이 생기면 이 기록을 다시 본다.
\"\"\""""),
    ("run", """assert "..." not in ADR_0002
title, sec = parse_adr(ADR_0002)
assert title.startswith("ADR-0002") and check_adr(ADR_0002) == []
assert list(sec) == ["상태", "맥락", "결정", "검토한 대안", "결과"]
assert "가짜" in sec["맥락"] and "간격" in sec["검토한 대안"]
print('통과')"""),
    ("sol", """채택한 결정이므로 상태는 채택이다. 결과에는 좋아지는 것만이 아니라 알림을 놓칠 위험과 주소를 바깥에 여는 부담을 함께 적는다. 이 기록은 과목 결정 기록 모음의 둘째 기록이다."""),
]
