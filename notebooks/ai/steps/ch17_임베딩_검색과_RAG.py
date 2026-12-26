CELLS = [
("md", r"""
# 17장 실습. 임베딩 검색과 RAG

**목표:** 자료 없이 묻기와 정답 문장을 넣고 묻기의 형식을 만들고, 위키백과 문서를 청크로 나눈다. 숫자 경계를 지키는 정답 비교와 상위 k 적중률을 구현하고, 글자 두 개 조각 기준선을 만든다. e5의 은닉 상태에서 패딩을 뺀 평균과 L2 정규화를 직접 구현해 모든 청크를 임베딩하고, 같은 평가로 기준선과 비교한다. 검색한 청크로 프롬프트를 조립해 답을 생성하고, 채점 함수와 2×2 오류 표를 만든다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 shape, 정규화, 직접 구현과 라이브러리 결과의 일치, 계약 조건(청크 길이 상한, 함수의 반환 꼴, 프롬프트 형식)만 본다. **생성된 문장의 내용과 특정 점수는 검사하지 않는다.** 모델과 PC, 받은 문서의 판에 따라 달라질 수 있기 때문이다.
- 함수 문제는 **입력을 바꾸지 않는다.**
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**자원:** 원고 17-3절의 코드로 위키백과 문서 25개를 `EDU_DATA_DIR/ko-wiki-docs/docs.jsonl`에 받아 두고, 16장의 Qwen2.5-0.5B-Instruct와 e5(`intfloat/multilingual-e5-small`)를 캐시에 받아 둔다. 두 모델을 함께 올리면 메모리를 약 2.9GB 쓰므로, 이 노트북을 두 개 동시에 열지 않는다. 모델은 첫 셀에서 **한 번만** 불러와 끝까지 쓴다.

```python
from huggingface_hub import snapshot_download
snapshot_download("Qwen/Qwen2.5-0.5B-Instruct")
E5_FILES = ["config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json",
            "special_tokens_map.json", "sentencepiece.bpe.model"]  # 필요한 파일만 받는다(약 0.5GB)
snapshot_download("intfloat/multilingual-e5-small", allow_patterns=E5_FILES)
```

**출처:** 문서는 한국어 위키백과 기여자들의 글이고 라이선스는 CC BY-SA 4.0이다. 문서 제목과 받은 판 번호는 아래 첫 셀이 출력한다. 원고 17-19절 표와 비교한다.

권장 시간: 1시간 20분. 해설 노트북 전체 실행은 이 원고를 실행한 PC(CPU 4스레드)에서 약 2분 40초~3분 20초가 걸렸다(두 모델 불러오기, 청크 임베딩 약 1~2분, 답 생성 4번 포함).
"""),
("run", r"""
import json, os, time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

os.environ["HF_HUB_OFFLINE"] = "1"
from transformers import AutoModel, AutoModelForCausalLM, AutoTokenizer

DATA = os.environ.get("EDU_DATA_DIR", str(Path.home() / ".cache" / "edu-app" / "data"))
with open(Path(DATA) / "ko-wiki-docs" / "docs.jsonl", encoding="utf-8") as f:
    docs = [json.loads(line) for line in f]
print(len(docs), "개 문서:", ", ".join(f"{d['title']}({d['revid']})" for d in docs))

t0 = time.perf_counter()
tok = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct")
model = AutoModelForCausalLM.from_pretrained("Qwen/Qwen2.5-0.5B-Instruct", dtype=torch.float32)
model.eval()
e5_tok = AutoTokenizer.from_pretrained("intfloat/multilingual-e5-small")
e5 = AutoModel.from_pretrained("intfloat/multilingual-e5-small")
e5.eval()
print(f"두 모델 불러오기 {time.perf_counter() - t0:.1f}초")

GREEDY = dict(do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)

def ask(messages, max_new_tokens=48):
    # 대화를 템플릿으로 바꿔 그리디로 답한다. (답, 입력 토큰 수)
    c = tok.apply_chat_template(messages, add_generation_prompt=True, return_dict=True, return_tensors="pt")
    o = model.generate(**c, max_new_tokens=max_new_tokens, **GREEDY)
    n_in = c["input_ids"].shape[1]
    return tok.decode(o[0, n_in:], skip_special_tokens=True).strip(), n_in
"""),

("md", r"""
## 문제 1. 자료 없이 묻기와 정답 문장을 넣고 묻기 (코드)

`make_messages(question, passage=None)`를 쓰세요. 대화 리스트를 돌려줍니다.

- `passage`가 `None`이면 사용자 메시지 하나: `[{"role": "user", "content": question}]`
- `passage`가 있으면 사용자 메시지 하나의 내용이 `"자료: {passage}\n\n질문: {question}"`

<details><summary>힌트</summary>

f-문자열 `f"자료: {passage}\n\n질문: {question}"`. 리스트 안에 딕셔너리 하나다.
</details>
"""),
("todo", r"""
def make_messages(question, passage=None):
    pass   # 작성
""", r"""
def make_messages(question, passage=None):
    if passage is None:
        return [{"role": "user", "content": question}]
    return [{"role": "user", "content": f"자료: {passage}\n\n질문: {question}"}]
"""),
("run", r"""
q1 = "현존하는 가장 오래된 금속활자 인쇄본은 몇 년에 찍혔어?"
p1 = "백운화상이 입적하고 3년 뒤인 1377년(우왕 3년)에 흥덕사(興德寺)에서 금속활자로 찍어 낸 것이 초인본(初印本)이다."
# p1 출처: 한국어 위키백과 「직지심체요절」(판 42110706), CC BY-SA 4.0, 한 문장만 옮김
m_plain, m_ctx = make_messages(q1), make_messages(q1, p1)
assert m_plain == [{"role": "user", "content": q1}], f"자료가 없으면 사용자 메시지 하나: {m_plain}"
assert isinstance(m_ctx, list) and len(m_ctx) == 1 and m_ctx[0]["role"] == "user", "자료가 있어도 사용자 메시지 하나"
assert m_ctx[0]["content"] == "자료: " + p1 + "\n\n질문: " + q1, "내용은 '자료: …' 빈 줄 '질문: …'"
for name, msgs in [("자료 없이", m_plain), ("정답 문장을 넣고", m_ctx)]:
    a, n = ask(msgs)
    assert isinstance(a, str) and n > 0
    print(f"{name} ({n}토큰): {a!r}")
print("통과")
"""),
("sol", r"""
같은 모델이라도 답이 적힌 문장을 입력에 넣으면 그 문장에서 답을 찾아 옮길 수 있다(열린 책 시험). 가중치는 바뀌지 않았다. 실제로는 문서가 많아 어느 문장을 넣을지 찾는 검색이 필요하다. 이것이 검색 증강 생성(RAG)의 출발점이다. 생성된 문장은 PC와 버전에 따라 다를 수 있어 점검하지 않았다.
"""),

("md", r"""
## 문제 2. 청크 함수 (코드)

절 나누기 `split_sections`와 문장 나누기 `split_sentences`는 아래에 주어져 있다. 두 함수를 쓰세요.

1. `pack(units, target, sep=" ")`: 조각들을 순서대로 이어 붙이되, 이미 모은 글에 `sep`과 다음 조각을 붙이면 `target`을 넘을 때 끊습니다. 조각 하나가 `target`보다 길면 그대로 한 조각입니다.
2. `make_chunks(doc, target=600, min_len=30)`: 절마다(`SKIP` 절은 버림) 문단 목록을 만들고, `target`보다 긴 문단은 `pack(split_sentences(p), target)`으로 먼저 나눈 뒤, 문단들을 `pack(…, target, sep="\n")`으로 이어 붙입니다. `min_len`자 미만은 버리고, 남은 것마다 `{"title": 문서 제목, "sec": 절 이름, "text": 글}`을 돌려줍니다.

<details><summary>힌트</summary>

1. `if buf and len(buf) + len(sep) + len(u) > target: out.append(buf); buf = u`, 아니면 `buf = buf + sep + u if buf else u`. 끝에 남은 `buf`도 넣는다.
2. `units += [p] if len(p) <= target else pack(split_sentences(p), target)`.
</details>
"""),
("run", r"""
SKIP = {"같이 보기", "각주", "주해", "참고 문헌", "참고 자료", "외부 링크"}

def split_sections(text):
    out = [["", []]]
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("=="):
            out.append([line.strip("= "), []])
        elif line:
            out[-1][1].append(line)
    return out

def split_sentences(para):
    parts = para.split(". ")
    return [s + "." for s in parts[:-1]] + [parts[-1]]
"""),
("todo", r"""
def pack(units, target, sep=" "):
    pass   # 작성

def make_chunks(doc, target=600, min_len=30):
    pass   # 작성
""", r"""
def pack(units, target, sep=" "):
    out, buf = [], ""
    for u in units:
        if buf and len(buf) + len(sep) + len(u) > target:
            out.append(buf)
            buf = u
        else:
            buf = buf + sep + u if buf else u
    if buf:
        out.append(buf)
    return out

def make_chunks(doc, target=600, min_len=30):
    chunks = []
    for sec, paras in split_sections(doc["text"]):
        if sec in SKIP:
            continue
        units = []
        for p in paras:
            units += [p] if len(p) <= target else pack(split_sentences(p), target)
        for text in pack(units, target, sep="\n"):
            if len(text) >= min_len:
                chunks.append({"title": doc["title"], "sec": sec, "text": text})
    return chunks
"""),
("run", r"""
assert pack(["a" * 8, "b" * 8, "c" * 15, "d" * 3, "e" * 4], 20) == ["a" * 8 + " " + "b" * 8, "c" * 15 + " ddd", "eeee"], "구분자 길이까지 세어 target을 넘기 직전에 끊습니다"
assert pack(["x" * 30, "y"], 20) == ["x" * 30, "y"], "target보다 긴 조각은 그대로 한 조각"
toy = {"title": "예시", "text": "첫째 문단이다.\n둘째 문단이다.\n\n== 역사 ==\n"
       "이 문단은 문장 세 개로 되어 있다. 문장마다 열 자가 넘는다. 그래서 목표 길이를 넘는다.\n짧다.\n\n"
       "== 각주 ==\n각주는 버린다."}
before = dict(toy)
tc = make_chunks(toy, target=40, min_len=5)
assert tc is not None, "make_chunks: 결과를 return 하세요"
assert toy == before, "입력 문서가 바뀌었습니다"
assert [(c["sec"], len(c["text"])) for c in tc] == [("", 17), ("역사", 35), ("역사", 19)], f"{[(c['sec'], len(c['text'])) for c in tc]}"
assert tc[0]["text"] == "첫째 문단이다.\n둘째 문단이다." and tc[0]["title"] == "예시", "문단 사이는 줄바꿈으로 잇습니다"
chunks = [c for d in docs for c in make_chunks(d)]
for c in chunks:
    assert len(c["text"]) >= 30, "30자 미만은 버립니다"
    assert len(c["text"]) <= 600 or ". " not in c["text"], "600자를 넘는 청크는 문장 하나여야 합니다"
    assert c["sec"] not in SKIP, f"버릴 절이 남았습니다: {c['sec']}"
assert {c["title"] for c in chunks} == {d["title"] for d in docs}, "모든 문서에서 청크가 나와야 합니다"
chunk_texts = [f"{c['title']}: {c['text']}" for c in chunks]     # 두 검색 방법 모두 제목을 붙인 글을 쓴다
lengths = np.array([len(c["text"]) for c in chunks])
print("청크", len(chunks), "개, 길이 중앙값", int(np.median(lengths)), "최대", lengths.max())
print("통과")
"""),
("sol", r"""
절 제목에서 끊고 문단 경계를 지키면 서로 다른 주제가 한 청크에 섞이지 않는다. 짧은 절은 목표 길이를 채우지 못하고 끝나므로 청크 길이 중앙값은 목표의 절반쯤이 된다(원고 17-3절). 청크로 자르면 주어(문서 제목)가 떨어져 나가므로 검색에 쓰는 글에는 제목을 붙인다. 청크 수와 길이는 받은 문서의 판에 따라 조금 다를 수 있어 점검하지 않았다.
"""),

("md", r"""
## 문제 3. 정답 문자열 비교와 적중률 (코드)

두 함수를 쓰세요.

1. `contains_answer(text, answers)`: `answers` 중 하나가 `text`에 있고, 그 자리의 바로 앞 글자와 바로 뒤 글자가 **숫자가 아니면** `True`. 문자열의 처음과 끝은 숫자가 아닌 것으로 봅니다. 같은 정답이 여러 번 나오면 모든 자리를 확인합니다.
2. `hit_rate(ranked, golds, k)`: 질문마다 순위 목록 `ranked[i]`의 앞 `k`개에 정답 `golds[i]`가 있는 비율(0~1 float). 두 목록의 길이가 다르거나 질문이 없으면 ValueError를 냅니다.

<details><summary>힌트</summary>

1. `i = text.find(a)`, `while i != -1:` 안에서 `text[i - 1]`·`text[i + len(a)]`의 `.isdigit()`을 보고, 다음 자리는 `text.find(a, i + 1)`.
2. 먼저 질문이 없는 경우를 검사합니다. `zip(ranked, golds, strict=True)`로 순위와 정답을 짝지으면 길이가 다를 때 ValueError가 납니다. 앞 k개에 정답이 있는 질문 수를 전체 질문 수로 나눕니다.
</details>
"""),
("todo", r"""
def contains_answer(text, answers):
    pass   # 작성

def hit_rate(ranked, golds, k):
    pass   # 작성
""", r"""
def contains_answer(text, answers):
    for a in answers:
        i = text.find(a)
        while i != -1:
            before = text[i - 1] if i > 0 else " "
            after = text[i + len(a)] if i + len(a) < len(text) else " "
            if not before.isdigit() and not after.isdigit():
                return True
            i = text.find(a, i + 1)
    return False

def hit_rate(ranked, golds, k):
    if len(golds) == 0:
        raise ValueError("질문이 없습니다")
    return sum(g in r[:k] for r, g in zip(ranked, golds, strict=True)) / len(golds)
"""),
("run", r"""
r3 = [contains_answer(t, ["751"]) for t in ["751년", "1751년", "서기 751", "7510명", "1751년과 751년"]]
assert r3 == [True, False, True, False, True], f"{r3}. 앞뒤 글자가 숫자가 아닐 때만, 모든 자리를 확인합니다"
assert contains_answer("해발 1,947.06m", ["1,950", "1,947"]) is True, "허용 목록 중 하나만 있어도 True"
# 출처: 한국어 위키백과 「한라산」(판 42689884), CC BY-SA 4.0, 청크로 나누고 줄임
assert contains_answer("두 다리", ["두 사람"]) is False
ranked3 = [["측우기", "세종", "장영실"], ["세종", "한글날", "훈민정음"], ["제주도", "한라산", "독도"], ["김치", "비빔밥", "제주도"]]
golds3 = ["측우기", "한글날", "한라산", "판소리"]
for ranks, keys in [([], []), (ranked3[:-1], golds3), (ranked3, golds3[:-1])]:
    try:
        hit_rate(ranks, keys, 1)
    except ValueError:
        pass
    else:
        raise AssertionError("질문 수와 정답 수를 확인하세요")
assert [hit_rate(ranked3, golds3, k) for k in (1, 2, 3)] == [0.25, 0.75, 0.75], "질문 단위로 상위 k 안에 정답이 있는 비율"
EVAL = [("조선 세종 때 빗물의 양을 재려고 만든 그릇은 몇 년에 처음 만들어졌어?", "측우기", ["1441"]),
        ("현존하는 가장 오래된 금속활자 인쇄본은 몇 년에 찍혔어?", "직지심체요절", ["1377"]),
        ("신라의 돌로 쌓은 천문대는 어느 왕 때 지어졌어?", "첨성대", ["선덕여왕"]),
        ("대한민국에서 훈민정음 반포를 기념하는 국경일은 몇 월 며칠이야?", "한글날", ["10월 9일"]),
        ("임진왜란 때 지붕을 덮은 조선 군함을 만든 장군은 누구야?", "거북선", ["이순신"]),
        ("제주도 가운데 있는 산은 해발 몇 미터야?", "한라산", ["1,947", "1,950"]),
        ("허준이 쓴 의학책은 몇 년에 완성됐어?", "동의보감", ["1610"]),
        ("창과 아니리로 이야기를 엮고 고수가 북을 치는 전통 음악은 몇 년에 유네스코 걸작으로 선정됐어?", "판소리", ["2003"]),
        ("조선 태조가 한양에 세운 법궁은 몇 년에 창건됐어?", "경복궁", ["1395"]),
        ("샅바를 잡고 힘을 겨루는 민속 경기는 몇 사람이 겨뤄?", "씨름", ["두 사람"]),
        ("정조가 정약용의 거중기를 써서 쌓은 성곽은 몇 년에 완성됐어?", "수원 화성", ["1796"]),
        ("신라 재상 김대성이 토함산에 본존불을 모신 동굴 사원을 짓기 시작한 해는?", "석굴암", ["751"])]
REFUSE = [("한국 최초의 우주인은 누구야?", None, None), ("김치냉장고를 처음 만든 회사는 어디야?", None, None)]
questions = [q for q, _, _ in EVAL]
doc_text = {d["title"]: d["text"] for d in docs}
missing = [g for q, g, a in EVAL if not contains_answer(doc_text.get(g, ""), a)]
print(f"정답 문자열이 정답 문서에 있는 문항 {len(EVAL) - len(missing)}/{len(EVAL)}", "(문서 판이 바뀌었을 수 있음: " + str(missing) + ")" if missing else "")

def top_k(S, k):
    return np.argsort(-S, axis=1, kind="stable")[:, :k]

def hit_rates(S, k):
    # (상위 k 정답 문서 적중 수, 상위 k 정답 청크 포함 수)
    doc_hit = ans_hit = 0
    for (q, gold, answers), row in zip(EVAL, top_k(S[:len(EVAL)], k)):
        doc_hit += any(chunks[j]["title"] == gold for j in row)
        ans_hit += any(chunks[j]["title"] == gold and contains_answer(chunks[j]["text"], answers) for j in row)
    return doc_hit, ans_hit
print("통과")
"""),
("sol", r"""
단순 부분 문자열로 채점하면 정답 "751"이 "1751년"에도 걸린다. 앞뒤 글자가 숫자가 아닌지 확인하면 이런 오판을 막는다. 적중률은 질문마다 "상위 k 안에 정답이 있는가"를 센 비율이라 k가 커지면 줄지 않는다. 05장의 재현율과는 정의가 다르다. 이 장의 평가 질문은 정답 문서의 제목을 쓰지 않았다. 제목을 쓰면 낱말만 맞춰도 찾으므로 검색 방법의 차이가 드러나지 않는다.
"""),

("md", r"""
## 문제 4. 글자 두 개 조각 기준선 (코드)

`bigram_scores(chunk_texts, questions)`를 쓰세요. 08장 8-7절처럼 `CountVectorizer(analyzer="char_wb", ngram_range=(2, 2))`를 청크 글에 맞추고, 청크와 질문을 각각 변환해 행마다 L2 정규화한 뒤 코사인 유사도 행렬 `(질문 수, 청크 수)`를 보통 배열(`np.ndarray`)로 돌려줍니다. 희소 행렬은 그대로 두고 `sklearn.preprocessing.normalize`로 정규화합니다.

<details><summary>힌트</summary>

`vec = CountVectorizer(...).fit(chunk_texts)`, `D = normalize(vec.transform(chunk_texts))`, `Q = normalize(vec.transform(questions))`, `(Q @ D.T).toarray()`.
</details>
"""),
("todo", r"""
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize

def bigram_scores(chunk_texts, questions):
    pass   # 작성
""", r"""
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.preprocessing import normalize

def bigram_scores(chunk_texts, questions):
    vec = CountVectorizer(analyzer="char_wb", ngram_range=(2, 2)).fit(chunk_texts)
    D = normalize(vec.transform(chunk_texts))       # sparse, rows of length 1
    Q = normalize(vec.transform(questions))
    return (Q @ D.T).toarray()
"""),
("run", r"""
S4 = bigram_scores(["배송은 빨라요", "환불은 7일 안에", "배송 조회"], ["배송 빨라요?"])
assert isinstance(S4, np.ndarray) and S4.shape == (1, 3), "보통 배열 (질문 수, 청크 수)"
from sklearn.feature_extraction.text import CountVectorizer as _CV
_v = _CV(analyzer="char_wb", ngram_range=(2, 2)).fit(["배송은 빨라요", "환불은 7일 안에", "배송 조회"])
_a, _b = _v.transform(["배송 빨라요?"]).toarray()[0], _v.transform(["배송은 빨라요"]).toarray()[0]
assert abs(S4[0, 0] - _a @ _b / (np.linalg.norm(_a) * np.linalg.norm(_b))) < 1e-9, "코사인 유사도여야 합니다"
S_bg = bigram_scores(chunk_texts, questions)
assert S_bg.shape == (len(EVAL), len(chunks)), f"shape {S_bg.shape}"
assert S_bg.min() >= -1e-9 and S_bg.max() <= 1 + 1e-9, "횟수 벡터의 코사인은 0~1"
for k in (1, 3, 5):
    print(f"k={k}: 기준선 (정답 문서, 정답 청크) = {hit_rates(S_bg, k)} / 12")
print("통과")
"""),
("sol", r"""
글자 조각 검색은 질문과 같은 글자 묶음이 많은 청크를 고를 뿐 뜻을 보지 않는다. 질문에 다른 문서의 제목(「훈민정음」, 「제주도」)이 들어가거나, 다른 말로 풀어 쓰면 틀리기 쉽다. 원고에서는 k = 1에서 정답 문서 9개, 정답 청크 6개였다(받은 문서 판에 따라 다를 수 있다).
"""),

("md", r"""
## 문제 5. 패딩을 뺀 평균 (코드)

`mean_pool(h, mask)`를 쓰세요. 은닉 상태 `h (B, L, d)`와 `attention_mask (B, L)`(실제 토큰 1, 패딩 0)를 받아, 실제 토큰 벡터의 합을 실제 길이로 나눈 `(B, d)`를 돌려줍니다. 13장 13-9절 기준선 3과 같은 계산입니다.

<details><summary>힌트</summary>

`m = mask[:, :, None].float()`로 `(B, L, 1)`을 만들어 곱하고, `(h * m).sum(1) / m.sum(1)`.
</details>
"""),
("todo", r"""
def mean_pool(h, mask):
    pass   # 작성
""", r"""
def mean_pool(h, mask):
    m = mask[:, :, None].float()                     # (B, L, 1): real token 1, padding 0
    return (h * m).sum(1) / m.sum(1)
"""),
("run", r"""
h5 = torch.tensor([[[2., 4.], [4., 0.], [9., 9.]]])
r5 = mean_pool(h5, torch.tensor([[1, 1, 0]]))
assert r5 is not None and tuple(r5.shape) == (1, 2), "(B, d)를 return 하세요"
assert torch.allclose(r5, torch.tensor([[3., 2.]])), f"{r5}. 패딩 칸은 빼고 실제 길이로 나눕니다"
one = e5_tok(["query: 첨성대"], return_tensors="pt")
padded = e5_tok(["query: 첨성대"], padding="max_length", max_length=16, return_tensors="pt")
with torch.no_grad():
    h1 = e5(**one).last_hidden_state
    h2 = e5(**padded).last_hidden_state
assert h2.shape[1] == 16 and h1.shape[-1] == 384
v1, v2 = mean_pool(h1, one["attention_mask"]), mean_pool(h2, padded["attention_mask"])
assert torch.allclose(v1, v2, atol=1e-5), "패딩을 몇 칸 붙여도 같은 벡터여야 합니다"
assert not torch.allclose(h1.mean(1), h2.mean(1), atol=1e-5), "(참고) 단순 평균은 패딩에 따라 달라진다"
print("패딩 뺀 평균 일치, 차이 최대", float((v1 - v2).abs().max()))
print("통과")
"""),
("sol", r"""
`attention_mask`가 13장의 유효 위치 표시(`ids != 0`)와 같은 역할을 한다. 인코더 전용 모델(14장)은 패딩 마스크로 실제 토큰 위치의 벡터가 패딩의 영향을 받지 않게 하고, 평균에서도 패딩 칸을 빼면 같은 문장은 배치의 다른 문장 길이와 관계없이 같은 벡터가 된다. 계산 순서 차이로 소수 끝자리가 조금 다를 수 있어 `atol=1e-5`로 비교했다.
"""),

("md", r"""
## 문제 6. L2 정규화와 코사인 (코드)

두 함수를 쓰세요. `F.normalize`와 `F.cosine_similarity`는 쓰지 않습니다.

1. `l2_normalize(v)`: 2차원 텐서의 행마다 자기 L2 노름으로 나눕니다.
2. `cosine_matrix(A, B)`: `A (m, d)`와 `B (n, d)`의 모든 쌍의 코사인 유사도 `(m, n)`. `l2_normalize`와 행렬곱으로 계산합니다.

<details><summary>힌트</summary>

1. `v / v.norm(dim=-1, keepdim=True)`.
2. `l2_normalize(A) @ l2_normalize(B).T`.
</details>
"""),
("todo", r"""
def l2_normalize(v):
    pass   # 작성

def cosine_matrix(A, B):
    pass   # 작성
""", r"""
def l2_normalize(v):
    return v / v.norm(dim=-1, keepdim=True)

def cosine_matrix(A, B):
    return l2_normalize(A) @ l2_normalize(B).T      # dot product of unit vectors = cosine
"""),
("run", r"""
A6 = torch.tensor([[3., 4.], [1., 0.]])
n6 = l2_normalize(A6)
assert n6 is not None and torch.allclose(n6, torch.tensor([[0.6, 0.8], [1., 0.]])), f"{n6}"
assert torch.equal(A6, torch.tensor([[3., 4.], [1., 0.]])), "입력 텐서가 바뀌었습니다"
g6 = torch.Generator().manual_seed(0)
X6, Y6 = torch.randn(4, 384, generator=g6), torch.randn(5, 384, generator=g6)
C6 = cosine_matrix(X6, Y6)
assert C6 is not None and tuple(C6.shape) == (4, 5), "(m, n)"
assert torch.allclose(l2_normalize(X6), F.normalize(X6, dim=-1), atol=1e-6), "F.normalize와 같아야 합니다"
assert torch.allclose(C6, F.cosine_similarity(X6[:, None, :], Y6[None, :, :], dim=-1), atol=1e-5), "F.cosine_similarity와 같아야 합니다"
assert torch.allclose(cosine_matrix(2 * X6, Y6), C6, atol=1e-5), "코사인은 벡터 길이와 관계없다"
print("통과")
"""),
("sol", r"""
코사인은 내적을 두 노름의 곱으로 나눈 값이고, 정규화한 벡터는 노름이 1이라 내적만 남는다. 그래서 청크 벡터를 미리 정규화해 두면 질문 하나와 모든 청크의 유사도가 행렬곱 한 번으로 나온다. 정규화하지 않고 내적하면 내용과 관계없는 벡터 길이가 점수를 흔든다(원고 17-6절).
"""),

("md", r"""
## 문제 7. 전체 청크 임베딩과 상위 k (코드)

`embed(texts, prefix, batch_size=32)`를 쓰세요. 글 리스트 앞에 `prefix`를 붙여 `batch_size`개씩 e5 토크나이저(`padding=True, truncation=True, max_length=512, return_tensors="pt"`)로 바꾸고, `torch.no_grad()` 안에서 `last_hidden_state`를 `mean_pool`로 모은 뒤, 배치 결과를 이어 붙인 `(N, 384)`(정규화 전)를 돌려줍니다.

아래 점검 셀이 모든 청크를 `"passage: "`로 한 번 임베딩한다(약 1~2분).

<details><summary>힌트</summary>

`for i in range(0, len(texts), batch_size):`, `b = e5_tok([prefix + t for t in texts[i:i + batch_size]], …)`, `out.append(mean_pool(e5(**b).last_hidden_state, b["attention_mask"]))`, `torch.cat(out)`.
</details>
"""),
("todo", r"""
def embed(texts, prefix, batch_size=32):
    pass   # 작성
""", r"""
def embed(texts, prefix, batch_size=32):
    out = []
    for i in range(0, len(texts), batch_size):
        b = e5_tok([prefix + t for t in texts[i:i + batch_size]], padding=True, truncation=True,
                   max_length=512, return_tensors="pt")
        with torch.no_grad():
            out.append(mean_pool(e5(**b).last_hidden_state, b["attention_mask"]))
    return torch.cat(out)
"""),
("run", r"""
two = ["query: 측우기는 언제 만들었어?", "query: 첨성대"]
e7 = embed(["측우기는 언제 만들었어?", "첨성대"], "query: ", batch_size=1)
assert e7 is not None and tuple(e7.shape) == (2, 384), "(N, 384)"
b7 = e5_tok(two, padding=True, return_tensors="pt")
with torch.no_grad():
    ref7 = mean_pool(e5(**b7).last_hidden_state, b7["attention_mask"])
assert torch.allclose(e7, ref7, atol=1e-5), "배치 크기와 관계없이 같은 벡터(접두어를 앞에 붙였나요?)"
t0 = time.perf_counter()
P = F.normalize(embed(chunk_texts, "passage: "), dim=-1)
print(f"청크 임베딩 {time.perf_counter() - t0:.0f}초")
assert tuple(P.shape) == (len(chunks), 384) and torch.allclose(P.norm(dim=-1), torch.ones(len(chunks)), atol=1e-5), "정규화한 (청크 수, 384)"
all_questions = questions + [q for q, _, _ in REFUSE]
S_all = (F.normalize(embed(all_questions, "query: "), dim=-1) @ P.T).numpy()
S_e5 = S_all[:len(EVAL)]
assert S_all.shape == (14, len(chunks))
assert top_k(np.array([[0.5, 0.9, 0.9, 0.1]]), 2).tolist() == [[1, 2]], "동점이면 앞 번호가 먼저(stable)"
print("통과")
"""),
("sol", r"""
청크 벡터는 문서가 바뀌지 않는 한 한 번만 계산하면 된다. 질문이 오면 질문만 `"query: "`로 임베딩해 행렬곱 한 번으로 모든 청크와의 유사도를 얻는다(08장의 최근접 이웃 찾기, 전수 검색). 청크가 수백만 개면 근사 최근접 검색 도구(FAISS 등)를 쓴다.
"""),

("md", r"""
## 문제 8. e5 대 기준선, k = 1·3·5 (코드)

`compare(scores, ks=(1, 3, 5))`를 쓰세요. `scores`는 `{"기준선": S_bg, "e5": S_e5}`처럼 이름과 유사도 행렬의 딕셔너리입니다. `{(이름, k): hit_rates(S, k)}` 딕셔너리를 돌려줍니다.

<details><summary>힌트</summary>

딕셔너리 컴프리헨션 `{(name, k): hit_rates(S, k) for name, S in scores.items() for k in ks}`.
</details>
"""),
("todo", r"""
def compare(scores, ks=(1, 3, 5)):
    pass   # 작성
""", r"""
def compare(scores, ks=(1, 3, 5)):
    return {(name, k): hit_rates(S, k) for name, S in scores.items() for k in ks}
"""),
("run", r"""
r8 = compare({"기준선": S_bg, "e5": S_e5})
assert r8 is not None and set(r8) == {(n, k) for n in ("기준선", "e5") for k in (1, 3, 5)}, "키는 (이름, k)"
for name in ("기준선", "e5"):
    prev = (0, 0)
    for k in (1, 3, 5):
        d, a = r8[(name, k)]
        assert 0 <= a <= d <= 12, "포함 수는 적중 수보다 클 수 없다"
        assert d >= prev[0] and a >= prev[1], "k가 커지면 줄지 않는다"
        prev = (d, a)
for k in (1, 3, 5):
    print(f"k={k}: 기준선 {r8[('기준선', k)]}, e5 {r8[('e5', k)]}")
print("통과")
"""),
("sol", r"""
원고에서는 이 12문항에서 e5가 k = 1에 (11, 11), 기준선이 (9, 6)이었다. 차이가 가장 큰 곳은 k = 1의 정답 청크 포함이다. 질문 12개의 결과이므로 몇 개 차이를 일반적인 우열로 읽지 않고, 질문별로 어디서 틀렸는지 함께 본다. 값은 받은 문서의 판에 따라 다를 수 있어 점검하지 않았다.
"""),

("md", r"""
## 문제 9. 프롬프트 조립과 RAG 생성 (코드)

`build_messages(question, idx, system=SYSTEM)`를 쓰세요. 청크 번호 목록 `idx`의 청크(`chunk_texts`)에 `[1]`, `[2]`, …를 붙여 빈 줄(`"\n\n"`)로 이은 것을 `sources`라 하면, `[{"role": "system", "content": system}, {"role": "user", "content": f"자료:\n{sources}\n\n질문: {question}"}]`를 돌려줍니다.

점검 셀이 평가 질문 하나와 자료에 없는 질문 하나를 상위 3개 청크로 묻는다(생성 2번).

<details><summary>힌트</summary>

`"\n\n".join(f"[{n}] {chunk_texts[j]}" for n, j in enumerate(idx, start=1))`.
</details>
"""),
("run", r"""
SYSTEM = "아래 자료만 근거로 한국어 한 문장으로 답하고, 근거 번호를 [1]처럼 붙여라. 자료에 답이 없으면 '자료에 없음'이라고만 답하라."
"""),
("todo", r"""
def build_messages(question, idx, system=SYSTEM):
    pass   # 작성
""", r"""
def build_messages(question, idx, system=SYSTEM):
    sources = "\n\n".join(f"[{n}] {chunk_texts[j]}" for n, j in enumerate(idx, start=1))
    return [{"role": "system", "content": system},
            {"role": "user", "content": f"자료:\n{sources}\n\n질문: {question}"}]
"""),
("run", r"""
TOP3 = top_k(S_all, 3)
m9 = build_messages(all_questions[0], TOP3[0])
assert m9 is not None and [m["role"] for m in m9] == ["system", "user"], "시스템 다음 사용자"
u9 = m9[1]["content"]
assert u9.startswith("자료:\n[1] ") and u9.endswith("\n\n질문: " + all_questions[0]), "자료로 시작해 질문으로 끝납니다"
assert u9.index("[1] ") < u9.index("[2] ") < u9.index("[3] ") and "[4] " not in u9, "번호는 1부터 k까지 차례로"
assert chunk_texts[TOP3[0][0]] in u9, "청크 본문 전체를 넣습니다"
order9 = np.argsort(-S_all[0], kind="stable")
n_tok = [len(tok.apply_chat_template(build_messages(all_questions[0], order9[:k]), add_generation_prompt=True)) for k in (1, 3, 5)]
assert n_tok[0] < n_tok[1] < n_tok[2], "k가 커지면 프롬프트 토큰 수가 늘어난다"
print("k = 1, 3, 5 프롬프트 토큰", n_tok)
rag9 = {}
for i in (0, 12):
    a, n = ask(build_messages(all_questions[i], TOP3[i]))
    rag9[i] = a
    print(f"{i} ({n}토큰) {a!r}")
assert all(isinstance(a, str) for a in rag9.values())
print("통과")
"""),
("sol", r"""
시스템 지시는 자료만 근거로 하고, 근거 번호를 붙이고, 자료에 답이 없으면 "자료에 없음"이라고 답하게 한다. k가 커지면 청크 하나가 수백 토큰씩 더해져 프롬프트를 읽는 시간이 늘고, 작은 모델이 긴 자료에서 답을 골라내기도 어려워진다. 문맥 한도(32,768토큰)에는 한참 못 미친다. 생성된 문장은 검사하지 않았다.
"""),

("md", r"""
## 문제 10. 채점 함수와 2×2 오류 표 (코드)

두 함수를 쓰세요.

1. `grade(answer, answers)`: `answers`가 `None`(자료에 없는 질문)이면 답에 `"자료에 없음"`이 있으면 `True`, 아니면 `contains_answer(answer, answers)`.
2. `error_table(retrieved, correct)`: 질문마다의 검색 성공 여부 리스트와 생성(정답) 여부 리스트를 받아, `{(검색, 생성): [질문 번호, …]}` 딕셔너리를 돌려줍니다. 키는 `(True, True)`, `(True, False)`, `(False, True)`, `(False, False)` 네 개가 모두 있어야 하고, 번호는 오름차순입니다. 두 리스트의 길이가 다르면 ValueError를 냅니다.

<details><summary>힌트</summary>

1. `if answers is None: return "자료에 없음" in answer`.
2. `table = {(r, g): [] for r in (True, False) for g in (True, False)}`를 만들고 `table[(retrieved[i], correct[i])].append(i)`.
</details>
"""),
("todo", r"""
def grade(answer, answers):
    pass   # 작성

def error_table(retrieved, correct):
    pass   # 작성
""", r"""
def grade(answer, answers):
    if answers is None:                              # question not answerable from the sources
        return "자료에 없음" in answer
    return contains_answer(answer, answers)

def error_table(retrieved, correct):
    table = {(r, g): [] for r in (True, False) for g in (True, False)}
    for i, (r, g) in enumerate(zip(retrieved, correct, strict=True)):
        table[(r, g)].append(i)
    return table
"""),
("run", r"""
assert grade("[1] 1441년", ["1441"]) is True and grade("14410년", ["1441"]) is False
assert grade("자료에 없음", None) is True and grade("현대입니다.", None) is False, "자료에 없는 질문은 '자료에 없음'이 정답"
assert grade("주심 1명과 부심 2명", ["두 사람"]) is False
# 출처: 한국어 위키백과 「씨름」(판 42447424), CC BY-SA 4.0, 청크로 나누고 줄임
try:
    error_table([True, False], [True])
except ValueError:
    pass
else:
    raise AssertionError("질문별로 검색과 생성 기록이 모두 필요합니다")
t10 = error_table([True, True, False, True], [True, False, False, True])
assert t10 is not None and set(t10) == {(True, True), (True, False), (False, True), (False, False)}, "키 네 개"
assert t10 == {(True, True): [0, 3], (True, False): [1], (False, True): [], (False, False): [2]}, f"{t10}"
assert sum(len(v) for v in t10.values()) == 4, "모든 질문이 한 칸에 들어간다"
retrieved = [any(chunks[j]["title"] == g and contains_answer(chunks[j]["text"], a) for j in TOP3[i])
             for i, (q, g, a) in enumerate(EVAL)]
print("상위 3 정답 청크 포함(검색 성공)", sum(retrieved), "/ 12")
print("문제 9의 답 채점:", {i: grade(a, (EVAL + REFUSE)[i][2]) for i, a in rag9.items()})
print("통과")
"""),
("sol", r"""
RAG의 답이 틀리면 먼저 검색 실패인지 생성 실패인지 나눈다. 넘긴 자료에 답이 없었으면(검색 실패) 청크·k·임베딩을 고치고, 자료에 답이 있었는데 틀렸으면(생성 실패) 프롬프트·더 큰 모델·추가 학습(18장)을 살핀다. 원고의 12문항에서는 검색이 모두 성공했고, 틀린 9개는 모두 생성 실패였다. 허용 목록은 문서에서 정답의 뜻으로 쓰인 표기만 넣는다("부심 2명"을 "두 사람"의 답으로 보지 않는다).
"""),

("md", r"""
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 5의 `mean_pool`을 `h.mean(1)`로 바꾸고, 패딩 길이 점검이 실패하는 것을 확인했다.
- [ ] 문제 7에서 질문 접두어를 `""`로 바꿔 `S_e5`를 다시 만들고, 상위 3개가 바뀌는 질문이 있는지 보았다(전체 청크를 다시 임베딩하지 않아도 된다).
- [ ] 문제 9의 답을 근거 번호의 청크와 직접 비교해, 맞았는지·어디서 틀렸는지 적어 보았다.
- [ ] 원고 17-17절 선택 기준표의 줄을 내 말로 다시 적어 두었다.

다음 장(18장)에서는 두 모델을 함께 올린 메모리를 줄이는 방법(양자화)과 답 형식을 고치는 가벼운 미세조정을 다룬다.
"""),
]
