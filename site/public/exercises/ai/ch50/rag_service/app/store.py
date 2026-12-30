"""50-3절: 임베딩, 청크, SQLite 저장소, 전수 검색."""
import re
import sqlite3
import zlib

import numpy as np

DIM = 512
EMBEDDER = "char2-hash-512"   # 색인을 만든 임베딩 방식. 바꾸면 전체를 다시 임베딩한다


def embed(text):
    t = re.sub(r"\s+", "", text.lower())
    v = np.zeros(DIM, dtype=np.float32)
    for a, b in zip(t, t[1:]):
        v[zlib.crc32((a + b).encode()) % DIM] += 1.0
    n = np.linalg.norm(v)
    return v / n if n else v


def split_chunks(text, size=90):
    """'다.'로 끝나는 문장을 모아 size자 안팎의 청크로 만든다."""
    sents = [s.strip() for s in re.split(r"(?<=다\.)\s+", text) if s.strip()]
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


SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docs(
    doc_id TEXT PRIMARY KEY, version INTEGER NOT NULL, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chunks(
    chunk_id TEXT PRIMARY KEY,
    doc_id TEXT NOT NULL REFERENCES docs(doc_id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    vec BLOB NOT NULL);
"""


def open_store(path):
    con = sqlite3.connect(path, check_same_thread=False)
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(SCHEMA)
    with con:
        con.execute("INSERT OR IGNORE INTO meta VALUES ('embedder', ?)", (EMBEDDER,))
    saved = con.execute("SELECT value FROM meta WHERE key = 'embedder'").fetchone()[0]
    if saved != EMBEDDER:
        con.close()
        raise RuntimeError(f"색인은 {saved}로 만들었다. 지금 설정은 {EMBEDDER}다")
    return con


def upsert(con, doc_id, version, title, text):
    with con:                       # 한 트랜잭션: 중간에 실패하면 모두 되돌린다
        con.execute("BEGIN IMMEDIATE")   # 판을 읽기 전에 쓰기 잠금을 잡아 다른 갱신을 기다리게 한다
        row = con.execute("SELECT version FROM docs WHERE doc_id = ?", (doc_id,)).fetchone()
        if row and row[0] >= version:
            return "그대로"
        con.execute("DELETE FROM docs WHERE doc_id = ?", (doc_id,))   # 옛 청크도 함께 지워진다
        con.execute("INSERT INTO docs VALUES (?, ?, ?)", (doc_id, version, title))
        for i, chunk in enumerate(split_chunks(text)):
            con.execute("INSERT INTO chunks VALUES (?, ?, ?, ?)",
                        (f"{doc_id}#{i}", doc_id, chunk, embed(f"{title} {chunk}").tobytes()))
    return "갱신" if row else "추가"


def search(con, query, k=3):
    rows = con.execute("SELECT chunk_id, text, vec FROM chunks").fetchall()
    if not rows:
        return []
    mat = np.stack([np.frombuffer(v, dtype=np.float32) for _, _, v in rows])
    scores = mat @ embed(query)
    top = np.argsort(-scores, kind="stable")[:k]
    return [(rows[i][0], rows[i][1], round(float(scores[i]), 3)) for i in top]
