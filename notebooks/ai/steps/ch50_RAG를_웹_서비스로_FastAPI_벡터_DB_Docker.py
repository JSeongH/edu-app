"""50장 · 작은 RAG API 만들기."""

CELLS = [
    ("md", """# 50장 · 강의 노트 RAG를 API로

서버를 띄우지 않고 FastAPI의 TestClient로 확인한다. 인터넷 연결과 모델 내려받기가 필요 없다. 준비물은 `fastapi`, `httpx`, `numpy`다(00장 가상환경과 50-1절의 설치 명령).

색인 파일은 임시 폴더에 만들므로 노트북 폴더에 남지 않는다. 문제마다 예상 결과를 먼저 적고, 마지막에 커널을 재시작해 처음부터 다시 실행한다."""),
    ("run", """import os, re, secrets, sqlite3, tempfile, zlib
from contextlib import asynccontextmanager
from typing import Annotated
import numpy as np
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, ValidationError

DIM = 512
EMBEDDER = "char2-hash-512"
DB_PATH = os.path.join(tempfile.mkdtemp(prefix="rag50_"), "rag.db")

def embed(text):
    t = re.sub(r"\\s+", "", text.lower())
    v = np.zeros(DIM, dtype=np.float32)
    for a, b in zip(t, t[1:]):
        v[zlib.crc32((a + b).encode()) % DIM] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v

def split_chunks(text, size=90):
    sents = [s.strip() for s in re.split(r"(?<=다\\.)\\s+", text) if s.strip()]
    chunks, cur = [], ""
    for s in sents:
        if cur and len(cur) + 1 + len(s) > size:
            chunks.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        chunks.append(cur)
    return chunks

SCHEMA = \"\"\"
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docs(doc_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chunks(chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES docs(doc_id) ON DELETE CASCADE, text TEXT NOT NULL, vec BLOB NOT NULL);
\"\"\"

def open_store(path):
    con = sqlite3.connect(path, check_same_thread=False)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    with con:
        con.execute("INSERT OR IGNORE INTO meta VALUES ('embedder', ?)", (EMBEDDER,))
    return con

DOCS = {
    "overfit": (1, "과적합", "과적합은 학습 데이터에는 잘 맞지만 처음 보는 데이터에서 성능이 떨어지는 상태다. 훈련 손실은 계속 내려가는데 검증 손실이 다시 올라가면 과적합을 의심한다. 데이터를 늘리거나 규제를 더하거나 학습을 일찍 멈춰 줄인다."),
    "cv": (1, "교차 검증", "교차 검증은 데이터를 k개 묶음으로 나눠 한 묶음씩 돌아가며 검증에 쓰는 방법이다. 묶음 수가 5이면 모델을 다섯 번 학습한다. 평균과 함께 묶음 사이의 흔들림도 본다."),
    "rag": (1, "RAG", "RAG는 질문과 관련된 문서 조각을 먼저 검색하고 그 조각을 근거로 답을 생성하는 방법이다. 검색이 틀리면 생성이 아무리 좋아도 답이 틀린다. 그래서 검색과 생성을 따로 평가한다."),
    "kv": (1, "KV 캐시", "KV 캐시는 앞에서 계산한 키와 값을 저장해 다음 토큰을 만들 때 다시 계산하지 않게 한다. 문맥이 길수록 캐시가 차지하는 메모리가 커진다."),
}
con = open_store(DB_PATH)
print(DB_PATH.endswith("rag.db"), [len(split_chunks(t)) for _, _, t in DOCS.values()])"""),
]


def task(title, hint, signature, solution, tests):
    CELLS.extend([
        ("md", f"## {title}\n\n{hint}"),
        ("todo", signature + "\n    return ...", signature + "\n" + solution),
        ("run", tests + "\nprint('통과')"),
    ])


task("1. 청크 행 만들기", "본문을 split_chunks로 나눠 chunks 표에 넣을 행 목록을 만든다. 행은 (청크 ID, 문서 ID, 청크 글, 벡터 바이트)다. 청크 ID는 `문서ID#순번`(0부터)이고, 벡터는 `제목 + 공백 + 청크`를 embed한 float32 배열의 `.tobytes()`다.",
     "def chunk_rows(doc_id, title, text):",
     """    return [(f"{doc_id}#{i}", doc_id, chunk, embed(f"{title} {chunk}").tobytes())
            for i, chunk in enumerate(split_chunks(text))]""",
     """rows = chunk_rows("cv", *DOCS["cv"][1:])
assert [r[0] for r in rows] == ["cv#0", "cv#1"] and all(r[1] == "cv" for r in rows)
v = np.frombuffer(rows[0][3], dtype=np.float32)
assert v.shape == (512,) and abs(float(np.linalg.norm(v)) - 1) < 1e-5
assert np.allclose(v, embed("교차 검증 " + rows[0][2]))""")

task("2. 판 번호로 upsert", "한 트랜잭션(`with con:`) 안에서 먼저 `BEGIN IMMEDIATE`로 쓰기 잠금을 잡고 저장된 판을 읽는다. 저장된 판이 보낸 판보다 작지 않으면 아무것도 하지 않고 \"그대로\"를 돌려준다. 그 밖에는 docs의 옛 행을 지우고(청크는 ON DELETE CASCADE로 함께 지워진다) 새 행과 chunk_rows의 행을 넣는다. 처음 넣었으면 \"추가\", 바꿨으면 \"갱신\"을 돌려준다.",
     "def upsert(con, doc_id, version, title, text):",
     """    with con:
        con.execute("BEGIN IMMEDIATE")
        row = con.execute("SELECT version FROM docs WHERE doc_id = ?", (doc_id,)).fetchone()
        if row and row[0] >= version:
            return "그대로"
        con.execute("DELETE FROM docs WHERE doc_id = ?", (doc_id,))
        con.execute("INSERT INTO docs VALUES (?, ?, ?)", (doc_id, version, title))
        con.executemany("INSERT INTO chunks VALUES (?, ?, ?, ?)", chunk_rows(doc_id, title, text))
    return "갱신" if row else "추가\"""",
     """def count(doc_id=None):
    sql = "SELECT COUNT(*) FROM chunks" + (" WHERE doc_id = ?" if doc_id else "")
    return con.execute(sql, (doc_id,) if doc_id else ()).fetchone()[0]
assert [upsert(con, d, *DOCS[d]) for d in DOCS] == ["추가"] * 4 and count() == 7
assert upsert(con, "rag", *DOCS["rag"]) == "그대로"
short = "과적합은 처음 보는 데이터에서 성능이 떨어지는 상태다."
assert upsert(con, "overfit", 2, "과적합", short) == "갱신" and count("overfit") == 1
assert upsert(con, "overfit", 1, *DOCS["overfit"][1:]) == "그대로" and count("overfit") == 1
assert upsert(con, "overfit", 3, *DOCS["overfit"][1:]) == "갱신" and count() == 7""")

task("3. 전수 검색", "chunks 표의 모든 벡터와 질문 벡터의 내적을 계산해 높은 순서로 k개를 (청크 ID, 글, 점수)로 돌려준다. 점수는 소수 셋째 자리로 반올림한 float다. 청크가 없으면 빈 목록이다. 같은 점수면 표에 먼저 나온 청크가 앞이다(`np.argsort(-scores, kind=\"stable\")`).",
     "def search(con, query, k=3):",
     """    rows = con.execute("SELECT chunk_id, text, vec FROM chunks").fetchall()
    if not rows:
        return []
    mat = np.stack([np.frombuffer(v, dtype=np.float32) for _, _, v in rows])
    scores = mat @ embed(query)
    top = np.argsort(-scores, kind="stable")[:k]
    return [(rows[i][0], rows[i][1], round(float(scores[i]), 3)) for i in top]""",
     """hits = search(con, "키와 값을 저장하는 이유")
assert [h[0] for h in hits] == ["kv#0", "cv#0", "rag#0"] and hits[0][2] == 0.333
assert len(search(con, "과적합", k=2)) == 2 and isinstance(hits[0][2], float)
assert search(open_store(":memory:"), "아무 질문") == []""")

task("4. 근거 없음 판정", "hits는 search의 결과다. 비었거나 첫 점수가 min_score보다 낮으면 (\"no_evidence\", [])를 돌려준다. 아니면 (\"answered\", 점수가 min_score 이상인 청크 ID 목록)이다.",
     "def decide(hits, min_score=0.15):",
     """    if not hits or hits[0][2] < min_score:
        return "no_evidence", []
    return "answered", [c for c, _, s in hits if s >= min_score]""",
     """assert decide(search(con, "검증 손실이 올라가면 무슨 뜻이야?")) == ("answered", ["overfit#0"])
assert decide(search(con, "오늘 점심 메뉴 추천")) == ("no_evidence", [])
assert decide([]) == ("no_evidence", [])
assert decide([("a#0", "", 0.15), ("b#0", "", 0.1499)]) == ("answered", ["a#0"])""")

CELLS.extend([
    ("md", """## 5. 질문 형식

AskIn의 question은 1~500자, k는 기본값 3에 1~10 범위다. `Field(min_length=…, max_length=…)`와 `Field(default=…, ge=…, le=…)`로 적는다."""),
    ("todo", """class AskIn(BaseModel):
    question: str            # 길이 제약을 Field로 더한다
    k: int = 3               # 범위 제약을 Field로 더한다""",
     """class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    k: int = Field(default=3, ge=1, le=10)"""),
    ("run", """assert AskIn(question="RAG").k == 3 and AskIn.model_validate({"question": "RAG", "k": "5"}).k == 5
for bad in ({"question": ""}, {"question": "가" * 501}, {"question": "RAG", "k": 0}, {"question": "RAG", "k": 11}):
    try:
        AskIn.model_validate(bad)
    except ValidationError:
        continue
    raise AssertionError(f"거절해야 한다: {bad}")
print('통과')"""),
])

CELLS.append(("run", """class AskOut(BaseModel):
    status: str
    answer: str
    sources: list[str]

class DocIn(BaseModel):
    version: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=20000)

def extractive(question, hits):
    chunk_id, text, _ = hits[0]
    sents = [s if s.endswith(".") else s + "." for s in re.split(r"(?<=다\\.)\\s+", text)]
    best = max(sents, key=lambda s: float(embed(s) @ embed(question)))
    return f"{best} [{chunk_id}]"

def get_con():
    c = open_store(DB_PATH)
    try:
        yield c
    finally:
        c.close()

Con = Annotated[sqlite3.Connection, Depends(get_con)]
print("준비")"""))

task("6. /ask가 돌려줄 값", "search(con, body.question, body.k)와 decide로 판정한다. no_evidence면 answer는 \"강의 노트에서 근거를 찾지 못했다.\", answered면 extractive(body.question, hits)다. AskOut을 돌려준다.",
     "def answer_for(body, con):",
     """    hits = search(con, body.question, body.k)
    status, sources = decide(hits)
    if status == "no_evidence":
        return AskOut(status=status, answer="강의 노트에서 근거를 찾지 못했다.", sources=[])
    return AskOut(status=status, answer=extractive(body.question, hits), sources=sources)""",
     """app = FastAPI()

@app.post("/ask")
def ask(body: AskIn, con: Con) -> AskOut:
    return answer_for(body, con)

with TestClient(app) as client:
    ok = client.post("/ask", json={"question": "검증 손실이 올라가면 무슨 뜻이야?"}).json()
    no = client.post("/ask", json={"question": "오늘 점심 메뉴 추천"}).json()
    empty = client.post("/ask", json={"question": ""})
assert ok["status"] == "answered" and ok["answer"].endswith("[overfit#0]") and "검증 손실" in ok["answer"]
assert no == {"status": "no_evidence", "answer": "강의 노트에서 근거를 찾지 못했다.", "sources": []}
assert empty.status_code == 422""")

task("7. 관리 키", "환경 변수 RAG_ADMIN_KEY가 비어 있거나 없으면 늘 False다. 머리글 값 given이 None이어도 False다. 그 밖에는 두 값을 `.encode()`로 바이트로 바꿔 secrets.compare_digest로 비교한다.",
     "def authorized(given):",
     """    expected = os.environ.get("RAG_ADMIN_KEY", "")
    return bool(expected) and given is not None and secrets.compare_digest(given.encode(), expected.encode())""",
     """@app.put("/documents/{doc_id}")
def put_document(doc_id: str, body: DocIn, con: Con,
                 x_api_key: Annotated[str | None, Header()] = None):
    if not authorized(x_api_key):
        raise HTTPException(status_code=401, detail="관리 키가 필요하다")
    return {"result": upsert(con, doc_id, body.version, body.title, body.text)}

doc = {"version": 9, "title": "RAG", "text": DOCS["rag"][2]}
os.environ.pop("RAG_ADMIN_KEY", None)
with TestClient(app) as client:
    assert client.put("/documents/rag", json=doc).status_code == 401
    assert client.put("/documents/rag", json=doc, headers={"X-API-Key": ""}).status_code == 401
    os.environ["RAG_ADMIN_KEY"] = "class-demo-key"
    assert client.put("/documents/rag", json=doc, headers={"X-API-Key": "guess"}).status_code == 401
    assert client.put("/documents/rag", json=doc, headers={"X-API-Key": "é".encode("latin-1")}).status_code == 401
    assert client.put("/documents/rag", json=doc, headers={"X-API-Key": "class-demo-key"}).json() == {"result": "갱신"}
    assert client.put("/documents/rag", json=doc, headers={"X-API-Key": "class-demo-key"}).json() == {"result": "그대로"}""")

CELLS.append(("run", """EVAL = [
    ("검증 손실이 올라가는 건 무슨 신호야?", "overfit"), ("과적합을 줄이는 방법", "overfit"),
    ("데이터를 k개로 나눠 검증하는 방법", "cv"), ("묶음이 5개면 모델을 몇 번 학습해?", "cv"),
    ("검색과 생성을 따로 평가하는 이유", "rag"), ("문서 조각을 검색해서 답하는 방법", "rag"),
    ("다음 토큰을 만들 때 다시 계산하지 않으려면", "kv"), ("문맥이 길면 메모리가 커지는 이유", "kv"),
    ("서울에서 부산까지 기차 시간", None), ("주말 날씨 알려줘", None),
]
print(len(EVAL))"""))

task("8. HTTP로 평가하기", "client로 EVAL의 질문마다 /ask를 부른다. 정답 문서가 있는 질문은 sources 첫 번째의 문서 ID(`#` 앞)가 정답과 같으면 맞힌 것이다. 정답이 None인 질문은 status가 no_evidence면 맞힌 것이다. (맞힌 아는 질문 수, 아는 질문 수, 맞힌 모르는 질문 수, 모르는 질문 수)를 돌려준다.",
     "def evaluate(client, eval_set):",
     """    hit = known = unknown_ok = unknown = 0
    for question, gold in eval_set:
        body = client.post("/ask", json={"question": question}).json()
        top = body["sources"][0].split("#")[0] if body["sources"] else None
        if gold is None:
            unknown += 1
            unknown_ok += body["status"] == "no_evidence"
        else:
            known += 1
            hit += top == gold
    return hit, known, unknown_ok, unknown""",
     """with TestClient(app) as client:
    result = evaluate(client, EVAL)
    print(result)
    assert result == (8, 8, 2, 2)
    assert evaluate(client, [("주말 날씨 알려줘", "kv")]) == (0, 1, 0, 0)""")

CELLS.append(("md", """## 결론 쓰기

decide의 min_score를 0.05, 0.15, 0.30으로 바꿔 8번 평가를 다시 돌려 보자. 두 숫자(아는 질문 정답, 모르는 질문 정답)는 어느 방향으로 움직이는가? 문턱은 무엇으로 정해야 할까?

<details><summary>해설</summary>

문턱을 낮추면 모르는 질문에도 답하기 시작하고, 높이면 아는 질문도 no_evidence가 된다. 문턱은 평가 세트와 따로 둔 검증 질문으로 정하고, 평가 세트로 한 번 더 확인한다. 임베딩을 바꾸면 점수의 크기가 달라지므로 다시 정한다.
</details>"""))
