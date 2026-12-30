"""50-4~50-6절: 강의 노트 RAG API.

    export RAG_ADMIN_KEY="change-this-long-random-key"   # 영문·숫자·-·_로 정한다
    uvicorn app.main:app --port 8000
"""
import os
import re
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field

from .store import EMBEDDER, embed, open_store, search, upsert

DB_PATH = os.environ.get("RAG_DB_PATH", "rag.db")
MIN_SCORE = 0.15                    # 가장 가까운 청크가 이보다 낮으면 근거가 없다고 본다(50-5절)


class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    k: int = Field(default=3, ge=1, le=10)


class Hit(BaseModel):
    chunk_id: str
    text: str
    score: float


class AskOut(BaseModel):
    status: str                     # answered 또는 no_evidence
    answer: str
    sources: list[str]


class DocIn(BaseModel):
    version: int = Field(ge=1)
    title: str = Field(min_length=1, max_length=100)
    text: str = Field(min_length=1, max_length=20000)


@asynccontextmanager
async def lifespan(app):
    open_store(DB_PATH).close()     # 시작할 때 표와 임베딩 방식을 점검한다
    app.state.log = []
    yield


app = FastAPI(title="강의 노트 RAG", lifespan=lifespan)


@app.middleware("http")
async def timing(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - t0) * 1000
    request.app.state.log.append((request.url.path, response.status_code, ms))
    return response


def get_con():
    con = open_store(DB_PATH)       # 요청마다 연결을 열고 응답 뒤에 닫는다
    try:
        yield con
    finally:
        con.close()


Con = Annotated[sqlite3.Connection, Depends(get_con)]


@app.get("/health")
def health(con: Con):
    n = con.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    return {"status": "ok", "chunks": n, "embedder": EMBEDDER}


@app.post("/search")
def search_api(body: AskIn, con: Con) -> list[Hit]:
    return [Hit(chunk_id=c, text=t, score=s) for c, t, s in search(con, body.question, body.k)]


def extractive(question, hits):
    """가장 가까운 청크에서 질문과 가장 가까운 문장을 골라 근거 번호를 붙인다."""
    sents = [s if s.endswith(".") else s + "." for s in re.split(r"(?<=다\.)\s+", hits[0].text)]
    best = max(sents, key=lambda s: float(embed(s) @ embed(question)))
    return f"{best} [{hits[0].chunk_id}]"


generate = extractive               # 언어 모델을 쓸 때는 이 한 줄만 바꾼다


@app.post("/ask")
def ask(body: AskIn, con: Con) -> AskOut:
    hits = search_api(body, con)
    if not hits or hits[0].score < MIN_SCORE:
        return AskOut(status="no_evidence", answer="강의 노트에서 근거를 찾지 못했다.", sources=[])
    return AskOut(status="answered", answer=generate(body.question, hits),
                  sources=[h.chunk_id for h in hits if h.score >= MIN_SCORE])


def authorized(given):
    expected = os.environ.get("RAG_ADMIN_KEY", "")
    return bool(expected) and given is not None and secrets.compare_digest(given.encode(), expected.encode())


@app.put("/documents/{doc_id}")
def put_document(doc_id: str, body: DocIn, con: Con,
                 x_api_key: Annotated[str | None, Header()] = None):
    if not authorized(x_api_key):
        raise HTTPException(status_code=401, detail="관리 키가 필요하다")
    return {"doc_id": doc_id, "result": upsert(con, doc_id, body.version, body.title, body.text)}
