"""50-7절의 계약 시험과 평가. 프로젝트 폴더에서 `python -m pytest`로 실행한다.

시험마다 임시 폴더에 새 색인을 만들므로 실행 중인 서버의 rag.db를 건드리지 않는다.
"""
import importlib
import re
import threading
import time

import pytest
from fastapi.testclient import TestClient

KEY = "test-admin-key"
DOCS = {
    "overfit": (1, "과적합", "과적합은 학습 데이터에는 잘 맞지만 처음 보는 데이터에서 성능이 떨어지는 상태다. 훈련 손실은 계속 내려가는데 검증 손실이 다시 올라가면 과적합을 의심한다. 데이터를 늘리거나 규제를 더하거나 학습을 일찍 멈춰 줄인다."),
    "cv": (1, "교차 검증", "교차 검증은 데이터를 k개 묶음으로 나눠 한 묶음씩 돌아가며 검증에 쓰는 방법이다. 묶음 수가 5이면 모델을 다섯 번 학습한다. 평균과 함께 묶음 사이의 흔들림도 본다."),
    "rag": (1, "RAG", "RAG는 질문과 관련된 문서 조각을 먼저 검색하고 그 조각을 근거로 답을 생성하는 방법이다. 검색이 틀리면 생성이 아무리 좋아도 답이 틀린다. 그래서 검색과 생성을 따로 평가한다."),
    "kv": (1, "KV 캐시", "KV 캐시는 앞에서 계산한 키와 값을 저장해 다음 토큰을 만들 때 다시 계산하지 않게 한다. 문맥이 길수록 캐시가 차지하는 메모리가 커진다."),
}
EVAL = [
    ("검증 손실이 올라가는 건 무슨 신호야?", "overfit"),
    ("과적합을 줄이는 방법", "overfit"),
    ("데이터를 k개로 나눠 검증하는 방법", "cv"),
    ("묶음이 5개면 모델을 몇 번 학습해?", "cv"),
    ("검색과 생성을 따로 평가하는 이유", "rag"),
    ("문서 조각을 검색해서 답하는 방법", "rag"),
    ("다음 토큰을 만들 때 다시 계산하지 않으려면", "kv"),
    ("문맥이 길면 메모리가 커지는 이유", "kv"),
    ("서울에서 부산까지 기차 시간", None),
    ("주말 날씨 알려줘", None),
]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("RAG_DB_PATH", str(tmp_path / "rag.db"))
    monkeypatch.setenv("RAG_ADMIN_KEY", KEY)
    import app.main
    main = importlib.reload(app.main)          # 바꾼 RAG_DB_PATH를 읽게 다시 불러온다
    with TestClient(main.app) as c:
        for doc_id, (version, title, text) in DOCS.items():
            r = c.put(f"/documents/{doc_id}", json={"version": version, "title": title, "text": text},
                      headers={"X-API-Key": KEY})
            assert r.status_code == 200
        yield c


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "chunks": 7, "embedder": "char2-hash-512"}


def test_rejects_bad_input(client):
    assert client.post("/ask", json={"question": ""}).status_code == 422
    assert client.post("/ask", json={"question": "x" * 501}).status_code == 422
    assert client.post("/search", json={"question": "RAG", "k": 0}).status_code == 422


def test_admin_key(client):
    doc = {"version": 2, "title": "과적합", "text": "과적합은 처음 보는 데이터에서 성능이 떨어지는 상태다."}
    assert client.put("/documents/overfit", json=doc).status_code == 401
    assert client.put("/documents/overfit", json=doc, headers={"X-API-Key": "guess"}).status_code == 401
    assert client.put("/documents/overfit", json=doc, headers={"X-API-Key": "é".encode("latin-1")}).status_code == 401
    assert client.put("/documents/overfit", json=doc, headers={"X-API-Key": KEY}).json()["result"] == "갱신"
    assert client.put("/documents/overfit", json=doc, headers={"X-API-Key": KEY}).json()["result"] == "그대로"
    assert client.get("/health").json()["chunks"] == 6


@pytest.mark.parametrize("first, second", [(2, 3), (3, 2)])
def test_overlapping_updates_keep_newest(tmp_path, first, second):
    """먼저 온 갱신이 옛 행을 지우기 직전에 다른 갱신이 끼어들어도 판 3만 남는다."""
    from app.store import open_store, upsert
    path = str(tmp_path / "race.db")
    a, b = open_store(path), open_store(path)
    upsert(a, "doc", 1, "제목", "판 1의 글이다.")
    other = threading.Thread(target=upsert, args=(b, "doc", second, "제목", f"판 {second}의 글이다."))

    def interrupt(sql):
        if sql.startswith("DELETE FROM docs") and other.ident is None:
            other.start()
            time.sleep(0.3)             # 잠금이 없으면 이 사이에 다른 갱신이 끝난다

    a.set_trace_callback(interrupt)
    upsert(a, "doc", first, "제목", f"판 {first}의 글이다.")
    other.join()
    assert a.execute("SELECT version FROM docs").fetchall() == [(3,)]
    assert a.execute("SELECT text FROM chunks").fetchall() == [("판 3의 글이다.",)]
    a.close()
    b.close()


def test_contract(client):
    known = {h["chunk_id"] for h in client.post("/search", json={"question": "검증", "k": 10}).json()}
    for question, _ in EVAL:
        body = client.post("/ask", json={"question": question}).json()
        cited = set(re.findall(r"\[([^\]]+)\]", body["answer"]))
        if body["status"] == "no_evidence":
            assert body["sources"] == [] and not cited
        else:
            assert cited <= set(body["sources"]) <= known


def test_eval(client):
    hit = unknown_ok = 0
    for question, gold in EVAL:
        body = client.post("/ask", json={"question": question}).json()
        top = body["sources"][0].split("#")[0] if body["sources"] else None
        if gold is None:
            unknown_ok += body["status"] == "no_evidence"
        else:
            hit += top == gold
    assert hit == 8 and unknown_ok == 2
