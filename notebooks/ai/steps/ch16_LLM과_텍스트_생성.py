from hashlib import sha256


def H(v):
    """객관식·예측 답의 지문(문제지에 답이 그대로 보이지 않게)."""
    return sha256(str(v).strip().upper().encode()).hexdigest()[:12]


CELLS = [
("md", """
# 16장 실습. LLM과 텍스트 생성

**목표:** 바이그램 확률표와 한 칸 밀기로 언어 모델의 학습 예시를 만들고, BPE 병합을 직접 구현한다. Qwen2.5-0.5B-Instruct를 불러와 토크나이저·매개변수·로짓을 읽고, 안정적인 소프트맥스와 온도·top-k·top-p를 구현한다. 그리디 생성 루프를 직접 만들어 `generate`와 맞추고, 대화 템플릿으로 질문하며, 퍼플렉시티를 직접 계산해 `labels=` 손실과 맞춘다.

- 빈칸(`# 작성하세요`)을 채우고 바로 아래 점검 셀을 실행하면 "통과"가 나온다.
- 점검 셀은 shape, 직접 구현과 PyTorch·transformers 결과의 일치, 계약 조건(토큰 수·확률의 합·형식)만 본다. **생성된 문장의 내용은 검사하지 않는다.** 같은 모델이라도 PC와 버전에 따라 문장이 달라질 수 있기 때문이다.
- 함수 문제는 **입력을 바꾸지 않는다.**
- 문제 1~3과 7은 모델 없이 풀 수 있다. 모델은 문제 4 앞의 셀에서 **한 번만** 불러와 끝까지 쓴다.
- 막히면 `힌트`를 연다. 다 푼 뒤 `실습/해설/`의 같은 파일과 비교한다.
- 끝나면 **커널 재시작 후 모두 실행**(Restart & Run All)으로 처음부터 통과하는지 확인한다.

**모델:** 문제 4부터 Qwen2.5-0.5B-Instruct(내려받기 약 1GB)를 쓴다. 원고 16-4절의 안내대로 인터넷이 되는 곳에서 한 번 캐시에 받아 둔다. 모델을 불러오면 파이썬 프로세스가 메모리를 약 2.4GB 쓰므로, 이 노트북을 두 개 동시에 열어 각각 모델을 불러오지 않는다.

```python
from huggingface_hub import snapshot_download
snapshot_download("Qwen/Qwen2.5-0.5B-Instruct")
```

권장 시간: 1시간 20분. 해설 노트북 전체 실행은 이 원고를 실행한 PC(CPU 4스레드)에서 약 40초 걸렸다(모델 불러오기 포함).
"""),
("run", """
import hashlib, math, os, time
import torch

def check(name, value, digest):
    assert value is not None, f"{name}: 답을 적으세요"
    got = hashlib.sha256(str(value).strip().upper().encode()).hexdigest()[:12]
    assert got == digest, f"{name}: 다시 생각해 보세요"
    print(name, "통과")

print("torch", torch.__version__)
"""),

("md", """
## 문제 1. 바이그램 확률표와 문장 확률 (코드)

두 함수를 쓰세요.

1. `bigram_counts(corpus)`: 문장 리스트(단어는 공백으로 구분)를 받아, 문장마다 앞에 `"<s>"`, 뒤에 `"</s>"`를 붙인 뒤 이웃한 두 단어의 횟수를 센 중첩 딕셔너리 `counts[앞 단어][다음 단어] = 횟수`를 돌려줍니다.
2. `sentence_prob(counts, s)`: 연쇄 규칙과 바이그램 근사로 문장 `s`의 확률 $\\prod P(\\text{다음} \\mid \\text{앞})$을 돌려줍니다. $P(b \\mid a) = N(a, b) / N(a)$이고, 표에 없는 쌍의 확률은 0입니다.

<details><summary>힌트</summary>

1. `words = ["<s>"] + s.split() + ["</s>"]`, `for prev, nxt in zip(words[:-1], words[1:])`, `row = counts.setdefault(prev, {})`, `row[nxt] = row.get(nxt, 0) + 1`.
2. `p *= counts[prev].get(nxt, 0) / sum(counts[prev].values())`.
</details>
"""),
("todo", """
def bigram_counts(corpus):
    pass   # 작성

def sentence_prob(counts, s):
    pass   # 작성
""", """
def bigram_counts(corpus):
    counts = {}
    for s in corpus:
        words = ["<s>"] + s.split() + ["</s>"]
        for prev, nxt in zip(words[:-1], words[1:]):
            row = counts.setdefault(prev, {})
            row[nxt] = row.get(nxt, 0) + 1
    return counts

def sentence_prob(counts, s):
    words = ["<s>"] + s.split() + ["</s>"]
    p = 1.0
    for prev, nxt in zip(words[:-1], words[1:]):
        row = counts[prev]
        p *= row.get(nxt, 0) / sum(row.values())    # chain rule with the bigram approximation
    return p
"""),
("run", """
corpus1 = ["나는 친구 와 학교 에 간다", "나는 친구 와 논다", "친구 와 나는 집 에 간다",
           "동생 과 친구 와 나는 논다", "나는 학교 에 간다"]           # 원고 16-2절의 말뭉치
before1 = list(corpus1)
c1 = bigram_counts(corpus1)
assert c1 is not None, "bigram_counts: 결과를 return 하세요"
assert corpus1 == before1, "입력 리스트가 바뀌었습니다"
assert c1["<s>"] == {"나는": 3, "친구": 1, "동생": 1}, f"<s> 줄이 {c1.get('<s>')}입니다. 문장 앞에 <s>를 붙여 셉니다"
assert c1["와"] == {"학교": 1, "논다": 1, "나는": 2}, f"'와' 줄이 {c1.get('와')}입니다"
assert c1["논다"] == {"</s>": 2}, "문장 끝 </s>도 다음 단어로 셉니다"
p1 = sentence_prob(c1, "나는 친구 와 논다")
assert p1 is not None, "sentence_prob: 결과를 return 하세요"
assert abs(p1 - 0.06) < 1e-12, f"확률이 {p1}입니다. 3/5 · 2/5 · 4/4 · 1/4 · 2/2 = 0.06"
assert sentence_prob(c1, "친구 와 학교 에 논다") == 0.0, "본 적 없는 쌍('에 논다')이 있으면 확률은 0입니다"
c1b = bigram_counts(["a b", "a c"])
assert abs(sentence_prob(c1b, "a b") + sentence_prob(c1b, "a c") - 1) < 1e-12, "두 문장 말뭉치에서 두 문장의 확률 합은 1이어야 합니다"
print("나는 친구 와 논다:", round(p1, 4))
print("통과")
"""),
("sol", """
연쇄 규칙 $P(x_1, \\dots, x_L) = \\prod_t P(x_t \\mid x_{<t})$는 늘 성립하는 등식이고, 바이그램은 그 조건을 바로 앞 단어 하나로 줄인 근사다. 횟수로만 확률을 정하면 말이 되는 문장도 본 적 없는 쌍이 하나만 있으면 확률이 0이 된다. 신경망 언어 모델은 앞부분 전체를 보고, 본 적 없는 조합에도 0이 아닌 확률을 준다.
"""),

("md", """
## 문제 2. 한 칸 밀기 (코드 + 예측)

1. `shift_pairs(x)`를 쓰세요. 1차원 토큰 ID 텐서 `x`(길이 L)를 받아 `(입력, 정답) = (x[:-1], x[1:])`을 돌려줍니다.
2. 토큰 50개짜리 문장 하나에서 나오는 (앞부분, 다음 토큰) 학습 예시의 개수를 정수로 `q2`에 적으세요.

<details><summary>힌트</summary>

1. 슬라이싱 두 번이면 된다. 입력의 위치 i와 정답의 위치 i가 "토큰 0~i → 토큰 i+1" 예시 하나다.
2. 첫 토큰은 앞부분이 없어 정답 쪽에 들어가지 않는다.
</details>
"""),
("todo", """
def shift_pairs(x):
    pass   # 작성

q2 = None
""", """
def shift_pairs(x):
    return x[:-1], x[1:]                             # input, target (shifted by one)

q2 = 49
"""),
("run", """
x2 = torch.tensor([10, 11, 12, 13, 14, 15, 16])
r2 = shift_pairs(x2)
assert r2 is not None and len(r2) == 2, "(입력, 정답) 두 개를 return 하세요"
inp2, tgt2 = r2
assert inp2.tolist() == [10, 11, 12, 13, 14, 15] and tgt2.tolist() == [11, 12, 13, 14, 15, 16], f"입력 {inp2.tolist()}, 정답 {tgt2.tolist()}입니다"
assert x2.tolist() == [10, 11, 12, 13, 14, 15, 16], "입력 텐서가 바뀌었습니다"
xr = torch.randint(0, 100, (30,), generator=torch.Generator().manual_seed(0))
a2, b2 = shift_pairs(xr)
assert len(a2) == len(b2) == 29 and torch.equal(a2[1:], b2[:-1]), "정답은 입력을 한 칸 왼쪽으로 민 것입니다"
print("예시 수", len(tgt2))
""" + f"""check("q2", q2, "{H(49)}")
"""),
("sol", """
토큰 L개 문장에서 예시는 L − 1개다. 14장의 미래 토큰 마스크 덕분에 위치 i의 출력은 토큰 0~i만 보므로, 문장 전체를 한 번 넣으면 L − 1개의 예측과 손실을 한꺼번에 얻는다. 사람이 라벨을 달지 않아도 글만 있으면 예시가 생기는 자기지도 학습이다.
"""),

("md", """
## 문제 3. BPE 병합 구현과 새 단어 나누기 (코드)

두 함수를 쓰세요.

1. `bpe_learn(word_freq, k)`: 단어와 횟수의 딕셔너리를 받아, 단어를 글자 조각으로 나눈 뒤 병합을 `k`번 합니다. 매번 이웃한 두 조각 쌍의 횟수를 **단어 횟수만큼** 세고, 가장 많은 쌍(같으면 튜플 사전순으로 앞선 쌍)을 합칩니다. 배운 병합 쌍의 리스트(예: `[("학", "교"), …]`)를 돌려줍니다.
2. `bpe_split(word, merges)`: 새 단어를 글자로 나눈 뒤 `merges`를 **배운 순서대로** 적용한 조각 리스트를 돌려줍니다.

<details><summary>힌트</summary>

- 조각을 튜플로 두면 딕셔너리 키가 된다: `vocab = {tuple(w): f for w, f in word_freq.items()}`.
- 가장 많은 쌍: `min(pc, key=lambda p: (-pc[p], p))`.
- 병합 하나를 적용하는 도우미 함수 `merge_pair(pieces, pair)`를 먼저 만들면 두 함수에서 같이 쓸 수 있다. 왼쪽부터 보며 `(pieces[i], pieces[i + 1]) == pair`이면 합쳐 넣고 `i += 2`.
</details>
"""),
("todo", """
def bpe_learn(word_freq, k):
    pass   # 작성

def bpe_split(word, merges):
    pass   # 작성
""", """
def merge_pair(pieces, pair):
    out, i = [], 0
    while i < len(pieces):
        if i + 1 < len(pieces) and (pieces[i], pieces[i + 1]) == pair:
            out.append(pieces[i] + pieces[i + 1])
            i += 2
        else:
            out.append(pieces[i])
            i += 1
    return tuple(out)

def bpe_learn(word_freq, k):
    vocab = {tuple(w): f for w, f in word_freq.items()}
    merges = []
    for _ in range(k):
        pc = {}
        for pieces, f in vocab.items():
            for a, b in zip(pieces[:-1], pieces[1:]):
                pc[(a, b)] = pc.get((a, b), 0) + f   # count each pair as often as the word appears
        if not pc:
            break
        best = min(pc, key=lambda p: (-pc[p], p))   # most frequent, ties by lexical order
        merges.append(best)
        vocab = {merge_pair(pieces, best): f for pieces, f in vocab.items()}
    return merges

def bpe_split(word, merges):
    pieces = tuple(word)
    for pair in merges:                              # apply in the learned order
        pieces = merge_pair(pieces, pair)
    return list(pieces)
"""),
("run", """
freq3 = {"학교에": 4, "학교는": 3, "학생은": 3, "학생이": 2, "교실에": 2}   # 원고 16-3절
before3 = dict(freq3)
m3 = bpe_learn(freq3, 4)
assert m3 is not None, "bpe_learn: 결과를 return 하세요"
assert freq3 == before3, "입력 딕셔너리가 바뀌었습니다"
assert [tuple(p) for p in m3] == [("학", "교"), ("학", "생"), ("학교", "에"), ("학교", "는")], f"병합이 {m3}입니다. 병합 뒤 조각으로 다시 세고, 동률은 사전순"
assert [tuple(p) for p in bpe_learn({"사과즙": 5, "사과": 2, "포도즙": 4}, 1)] == [("사", "과")], "쌍 횟수는 단어 횟수를 모두 더합니다"
assert bpe_split("학교가", m3) == ["학교", "가"], f"'학교가' → {bpe_split('학교가', m3)}"
assert bpe_split("교실은", m3) == ["교", "실", "은"], "맞는 병합이 없으면 글자로 남습니다"
assert bpe_split("학교에", m3) == ["학교에"], "배운 순서대로 적용하면 '학교에'는 한 조각입니다"
for w in ["학교가", "학생에", "교실은"]:
    print(w, "→", bpe_split(w, m3))
print("통과")
"""),
("sol", """
BPE는 횟수만 보고 합치므로 "학교에"처럼 조사까지 붙은 토큰도 생긴다. 서브워드가 조사 문제를 모두 해결하지는 않는다. 글자에서 시작한 BPE는 "학교가"의 `가`처럼 말뭉치에 없던 글자를 만나면 그 글자가 어휘에 없어 `<unk>`가 필요하다. `bpe_split`은 어휘를 확인하지 않고 글자로 자르기만 하므로 이 점이 드러나지 않는다. 바이트 256개에서 시작하는 바이트 단위 BPE는 어떤 글자도 바이트 조각까지는 나눌 수 있어 `<unk>`가 필요 없다.
"""),

("md", """
## 모델 불러오기(실행만)

여기서부터 Qwen2.5-0.5B-Instruct를 쓴다. 이 셀에서 **한 번만** 불러오고 끝까지 `tok`와 `model`을 다시 쓴다. `HF_HUB_OFFLINE=1`은 캐시만 쓰라는 뜻이라, 캐시에 모델이 없으면 오류가 난다(위의 내려받기 코드를 먼저 실행한다).
"""),
("run", """
os.environ["HF_HUB_OFFLINE"] = "1"                   # transformers를 불러오기 전에
from transformers import AutoModelForCausalLM, AutoTokenizer

NAME = "Qwen/Qwen2.5-0.5B-Instruct"
t0 = time.perf_counter()
tok = AutoTokenizer.from_pretrained(NAME)
model = AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32)
model.eval()
print(f"불러오기 {time.perf_counter() - t0:.1f}초")
"""),

("md", """
## 문제 4. Qwen 토크나이저 읽기 (코드 + 예측)

1. `token_info(s)`를 쓰세요. 문장 `s`를 `tok`로 나눠 `(글자 수, 토큰 수, 토큰마다 decode한 글 리스트, 전체 decode가 s와 같은지)`를 돌려줍니다.
2. 한글 "빨" 한 글자는 UTF-8로 몇 바이트인지 정수로 `q4`에 적으세요.

<details><summary>힌트</summary>

1. `ids = tok(s)["input_ids"]`, 조각은 `[tok.decode([i]) for i in ids]`, 왕복은 `tok.decode(ids) == s`.
2. `"빨".encode("utf-8")`로 확인해 봐도 된다.
</details>
"""),
("todo", """
def token_info(s):
    pass   # 작성

q4 = None
""", """
def token_info(s):
    ids = tok(s)["input_ids"]
    return len(s), len(ids), [tok.decode([i]) for i in ids], tok.decode(ids) == s

q4 = 3
"""),
("run", """
r4 = token_info("배송은 빨랐어요")
assert r4 is not None and len(r4) == 4, "(글자 수, 토큰 수, 조각 리스트, 왕복 여부) 네 개를 return 하세요"
n_chars, n_tok, pieces4, round4 = r4
assert (n_chars, n_tok) == (8, 8), f"글자·토큰 수가 {(n_chars, n_tok)}입니다"
assert len(pieces4) == n_tok and round4 is True, "조각은 토큰마다 하나, 전체 decode는 원래 문장과 같아야 합니다"
assert pieces4.count("�") + pieces4.count(" �") == 3, "' 빨'은 바이트 조각 세 개로 나뉘어 한 토큰씩 decode하면 �가 보입니다"
for s in ["The delivery was fast.", "ㅋㅋㅋㅋ 꿀잼", "철수가 영희를 도왔다", "😀"]:
    c, n, p, ok = token_info(s)
    assert ok, f"{s!r}의 왕복이 실패했습니다"
    print(f"{s!r}: 글자 {c}, 토큰 {n}", p)
print("unk_token:", tok.unk_token, "/ eos:", tok.eos_token, tok.eos_token_id)
""" + f"""check("q4", q4, "{H(3)}")
"""),
("sol", """
Qwen은 한국어를 대부분 음절 하나씩 토큰으로 나누고, 일부 글자는 UTF-8 바이트(한글 한 글자 3바이트) 조각으로 남는다. 한 조각씩 `decode`할 때 보이는 `�`는 깨짐이 아니라 글자의 일부만 바꾼 표시이고, 전체를 `decode`하면 원래 문장으로 정확히 돌아온다. 같은 뜻이라도 언어마다 토큰 수가 다르며(영어 22글자 5토큰, 한국어 8글자 8토큰), 토큰 수가 곧 계산 비용과 문맥 길이를 정한다. 바이트 단위 BPE라 `unk_token`은 `None`이다.
"""),

("md", """
## 문제 5. 매개변수·메모리·`logits` shape (코드)

두 함수를 쓰세요.

1. `param_memory(m)`: 모델 `m`의 매개변수 수와 float32 기준 매개변수 메모리(바이트)를 `(개수, 바이트)`로 돌려줍니다.
2. `logits_shape(text)`: 문장 하나를 `return_tensors="pt"`로 넣어 `torch.no_grad()` 안에서 계산한 `logits`의 shape을 튜플로 돌려줍니다.

<details><summary>힌트</summary>

1. `n = sum(p.numel() for p in m.parameters())`, 바이트는 `n * 4`. 입력 임베딩과 출력 층이 같은 텐서라 `parameters()`는 한 번만 센다.
2. `enc = tok(text, return_tensors="pt")`, `model(**enc).logits.shape`.
</details>
"""),
("todo", """
def param_memory(m):
    pass   # 작성

def logits_shape(text):
    pass   # 작성
""", """
def param_memory(m):
    n = sum(p.numel() for p in m.parameters())      # tied embedding is counted once
    return n, n * 4                                 # float32 = 4 bytes

def logits_shape(text):
    enc = tok(text, return_tensors="pt")
    with torch.no_grad():
        return tuple(model(**enc).logits.shape)
"""),
("run", """
r5 = param_memory(model)
assert r5 is not None and len(r5) == 2, "(개수, 바이트)를 return 하세요"
n5, b5 = r5
assert n5 == 494_032_768, f"매개변수 {n5:,}개입니다. 공유된 임베딩을 두 번 세지 않았는지 보세요"
assert b5 == n5 * 4, "float32는 매개변수 하나에 4바이트입니다"
assert model.lm_head.weight is model.get_input_embeddings().weight, "이 모델은 출력 층이 입력 임베딩을 다시 씁니다"
s5 = logits_shape("대한민국의 수도는")
assert s5 is not None, "logits_shape: 결과를 return 하세요"
L5 = len(tok("대한민국의 수도는")["input_ids"])
assert tuple(s5) == (1, L5, model.config.vocab_size), f"shape이 {s5}입니다. (B, L, V) = (1, {L5}, {model.config.vocab_size})"
assert model.config.vocab_size > len(tok), "임베딩 행이 토크나이저 ID 수보다 많다(여분의 행, 오류 아님)"
print(f"매개변수 {n5:,}개, {b5 / 1e9:.2f}GB, logits {tuple(s5)}")
print("통과")
"""),
("sol", """
매개변수 494,032,768개 × 4바이트 ≈ 1.98GB로, 00장의 어림셈(5억 × 4바이트 = 2GB)과 맞는다. 실제 프로세스 메모리는 계산 중간값과 라이브러리가 더해져 약 2.4GB다. 입력 `(1, L)`의 `logits`는 `(1, L, 151936)`이고, **위치 i의 로짓은 토큰 i+1의 점수**다. 임베딩 행 수 151,936이 토크나이저 ID 수 151,665보다 큰 것은 쓰이지 않는 여분의 행이라 오류가 아니다.
"""),

("md", """
## 문제 6. 안정적인 소프트맥스와 다음 토큰 상위 5개 (코드)

두 함수를 쓰세요.

1. `stable_softmax(z)`: 마지막 축을 따라 최댓값을 뺀 뒤 `exp`와 합으로 소프트맥스를 계산합니다. `torch.softmax`는 쓰지 않습니다.
2. `top5(text)`: 문장을 넣어 마지막 위치의 로짓을 `stable_softmax`로 확률로 바꾸고, 확률이 큰 5개를 `[(토큰 글, 확률), …]`(확률 내림차순, 확률은 float)로 돌려줍니다.

<details><summary>힌트</summary>

1. `z = z - z.max(dim=-1, keepdim=True).values`, `e = torch.exp(z)`, `e / e.sum(dim=-1, keepdim=True)`.
2. `logits[0, -1]`, `torch.topk(probs, 5)`, `tok.decode([int(i)])`.
</details>
"""),
("todo", """
def stable_softmax(z):
    pass   # 작성

def top5(text):
    pass   # 작성
""", """
def stable_softmax(z):
    z = z - z.max(dim=-1, keepdim=True).values      # same result, no overflow
    e = torch.exp(z)
    return e / e.sum(dim=-1, keepdim=True)

def top5(text):
    enc = tok(text, return_tensors="pt")
    with torch.no_grad():
        last = model(**enc).logits[0, -1]           # last position -> next token
    probs = stable_softmax(last)
    top = torch.topk(probs, 5)
    return [(tok.decode([int(i)]), float(p)) for p, i in zip(top.values, top.indices)]
"""),
("run", """
z6 = torch.tensor([1000.0, 999.0, 990.0])
s6 = stable_softmax(z6)
assert s6 is not None, "stable_softmax: 결과를 return 하세요"
assert torch.isfinite(s6).all(), f"큰 점수에서 {s6}가 나왔습니다. 최댓값을 먼저 뺍니다"
assert torch.allclose(s6, torch.softmax(z6, dim=0)), "torch.softmax와 같아야 합니다"
zr = torch.randn(3, 7, generator=torch.Generator().manual_seed(0)) * 30
assert torch.allclose(stable_softmax(zr), torch.softmax(zr, dim=-1), atol=1e-6), "2차원에서도 마지막 축을 따라 계산합니다"
assert torch.equal(z6, torch.tensor([1000.0, 999.0, 990.0])), "입력 텐서가 바뀌었습니다"
t6 = top5("대한민국의 수도는")
assert t6 is not None and len(t6) == 5, "(토큰, 확률) 5개를 return 하세요"
ps6 = [p for _, p in t6]
assert all(isinstance(p, float) for p in ps6) and ps6 == sorted(ps6, reverse=True), "확률은 float, 내림차순"
enc6 = tok("대한민국의 수도는", return_tensors="pt")
with torch.no_grad():
    ref6 = torch.topk(torch.softmax(model(**enc6).logits[0, -1], dim=-1), 5)
assert all(abs(a - float(b)) < 1e-5 for a, b in zip(ps6, ref6.values)), "torch.softmax로 구한 상위 5개 확률과 같아야 합니다"
assert 0 < sum(ps6) <= 1 + 1e-6, "상위 5개 확률의 합은 1 이하"
for t, p in t6:
    print(f"{t!r} {p:.3f}")
print("통과")
"""),
("sol", """
모든 점수에서 같은 값을 빼도 분자와 분모에 같은 $e^{-c}$가 곱해져 약분되므로 소프트맥스 결과는 같다. 최댓값을 빼면 가장 큰 지수가 $e^0 = 1$이라 넘치지 않는다. `torch.softmax`는 내부에서 이미 이렇게 계산한다. "대한민국의 수도는" 다음으로는 "서울"보다 물음표·"어디" 같은 토큰의 확률이 높았다(원고 16-5절). 언어 모델은 정답이 아니라 다음에 올 법한 토큰의 확률을 낸다.
"""),

("md", """
## 문제 7. 온도·top-k·top-p (코드)

모델 없이 작은 로짓으로 확인합니다. 세 함수를 쓰세요. 모두 1차원 로짓 `z`를 받아 **확률**(합 1)을 돌려줍니다.

1. `temperature_probs(z, T)`: $\\mathrm{softmax}(z / T)$.
2. `top_k_probs(z, k)`: 로짓이 큰 `k`개만 남기고(나머지는 확률 0) 다시 정규화한 확률.
3. `top_p_probs(z, p)`: 확률을 큰 순서로 더해 가다가 누적합이 처음 `p` 이상이 되는 토큰**까지** 남기고 다시 정규화한 확률.

<details><summary>힌트</summary>

- 잘라 낼 로짓을 `float("-inf")`로 바꾸고 `torch.softmax`를 하면 남은 것끼리 자동으로 다시 정규화된다(`z.masked_fill(조건, float("-inf"))`).
- top-k: `kth = torch.topk(z, k).values[-1]`, `z < kth`를 잘라 낸다.
- top-p: `sorted_p, order = torch.sort(probs, descending=True)`, `before = torch.cumsum(sorted_p, 0) - sorted_p`, `keep_sorted = before < p`, `keep = torch.zeros_like(keep_sorted)`, `keep[order] = keep_sorted`.
</details>
"""),
("todo", """
def temperature_probs(z, T):
    pass   # 작성

def top_k_probs(z, k):
    pass   # 작성

def top_p_probs(z, p):
    pass   # 작성
""", """
def temperature_probs(z, T):
    return torch.softmax(z / T, dim=-1)

def top_k_probs(z, k):
    kth = torch.topk(z, k).values[-1]
    return torch.softmax(z.masked_fill(z < kth, float("-inf")), dim=-1)

def top_p_probs(z, p):
    probs = torch.softmax(z, dim=-1)
    sorted_p, order = torch.sort(probs, descending=True)
    before = torch.cumsum(sorted_p, dim=0) - sorted_p   # mass before each token
    keep_sorted = before < p                             # keep the token that crosses p
    keep = torch.zeros_like(keep_sorted)
    keep[order] = keep_sorted
    return torch.softmax(z.masked_fill(~keep, float("-inf")), dim=-1)
"""),
("run", """
z7 = torch.tensor([2.0, 1.0, 0.5, 0.0, -1.0])        # 원고 16-6절의 로짓
z7_before = z7.clone()
t7 = temperature_probs(z7, 0.5)
assert t7 is not None, "temperature_probs: 결과를 return 하세요"
assert torch.allclose(t7, torch.tensor([0.829, 0.112, 0.041, 0.015, 0.002]), atol=1e-3), f"T=0.5: {t7}"
assert torch.allclose(temperature_probs(z7, 2.0), torch.tensor([0.375, 0.227, 0.177, 0.138, 0.084]), atol=1e-3), "T=2"
assert int(temperature_probs(z7, 0.01).argmax()) == 0 and temperature_probs(z7, 0.01)[0] > 0.999, "T → 0이면 그리디와 같다"
k7 = top_k_probs(z7, 2)
assert k7 is not None and torch.allclose(k7, torch.tensor([0.731, 0.269, 0.0, 0.0, 0.0]), atol=1e-3), f"top-k=2: {k7}"
p7 = top_p_probs(z7, 0.8)
assert p7 is not None, "top_p_probs: 결과를 return 하세요"
assert torch.allclose(p7, torch.tensor([0.629, 0.231, 0.140, 0.0, 0.0]), atol=1e-3), f"top-p=0.8: {p7}. 경계를 넘는 토큰(대구)까지 남깁니다"
assert int((top_p_probs(z7, 0.5) > 0).sum()) == 1, "top-p=0.5는 첫 토큰만 남는다"
zs = torch.tensor([-1.0, 0.5, 2.0, 0.0, 1.0])        # 정렬되지 않은 로짓
assert torch.allclose(top_p_probs(zs, 0.8), top_p_probs(z7, 0.8)[[4, 2, 0, 3, 1]], atol=1e-6), "정렬되지 않은 입력에서도 원래 순서로 돌려줍니다"
assert torch.equal(z7, z7_before), "입력 텐서가 바뀌었습니다"
g7a = torch.multinomial(p7, 20, replacement=True, generator=torch.Generator().manual_seed(0))
g7b = torch.multinomial(p7, 20, replacement=True, generator=torch.Generator().manual_seed(0))
assert torch.equal(g7a, g7b) and int(g7a.max()) <= 2, "같은 시드면 같은 추출, 잘린 토큰은 뽑히지 않는다"
print("T=0.5", [round(v, 3) for v in t7.tolist()])
print("top-p=0.8", [round(v, 3) for v in p7.tolist()])
print("통과")
"""),
("sol", """
온도가 낮으면 분포가 뾰족해지고($T \\to 0$이면 그리디), 높으면 납작해진다. 온도는 순서를 바꾸지 않는다. top-k는 분포와 관계없이 k개를, top-p는 분포가 뾰족하면 적게, 납작하면 많이 남긴다. transformers의 `generate`는 (반복 벌점) → 온도 → top-k → top-p → 다시 정규화 → 추출 순서로 적용한다. 잘린 토큰은 확률이 0이라 같은 시드의 추출에서도 절대 뽑히지 않는다.
"""),

("md", """
## 문제 8. 그리디 루프와 `generate` 일치 (코드 + 객관식)

1. `greedy_loop(input_ids, max_new_tokens, eos_ids)`를 쓰세요. `(1, L)` ID 텐서에서 시작해, 매번 전체를 모델에 넣어 마지막 위치 로짓의 `argmax`를 뒤에 붙입니다(`torch.cat`). 붙인 토큰이 `eos_ids`에 있으면 멈춥니다. 이어 붙인 `(1, L + n)` 텐서를 돌려줍니다.
2. 이 모델에서 `model.generate(**enc, do_sample=False)`만 주면 직접 만든 루프와 다를 수 있다. 결과를 바꾸는 남은 기본값을 고르세요. 기호를 `q8`에 적으세요.
   - `T`: `temperature` 0.7
   - `K`: `top_k` 20
   - `R`: `repetition_penalty` 1.1
   - `P`: `top_p` 0.8

<details><summary>힌트</summary>

1. `with torch.no_grad():` 안에서 `last = model(input_ids=ids).logits[0, -1]`, `nxt = last.argmax().reshape(1, 1)`, `ids = torch.cat([ids, nxt], dim=1)`.
2. 샘플링을 끄면 쓰이지 않는 설정은 무엇이고, 샘플링 여부와 관계없이 로짓을 바꾸는 설정은 무엇인가.
</details>
"""),
("todo", """
def greedy_loop(input_ids, max_new_tokens, eos_ids=()):
    pass   # 작성

q8 = None
""", """
def greedy_loop(input_ids, max_new_tokens, eos_ids=()):
    ids = input_ids
    with torch.no_grad():
        for _ in range(max_new_tokens):
            last = model(input_ids=ids).logits[0, -1]       # recompute everything each step
            nxt = last.argmax().reshape(1, 1)
            ids = torch.cat([ids, nxt], dim=1)
            if int(nxt) in eos_ids:
                break
    return ids

q8 = "R"
"""),
("run", """
GREEDY = dict(do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)
enc8 = tok("대한민국의 수도는", return_tensors="pt")
ids8_before = enc8["input_ids"].clone()
r8 = greedy_loop(enc8["input_ids"], 10, tuple(model.generation_config.eos_token_id))
assert r8 is not None, "greedy_loop: 결과를 return 하세요"
assert torch.equal(enc8["input_ids"], ids8_before), "입력 텐서가 바뀌었습니다"
assert tuple(r8.shape) == (1, enc8["input_ids"].shape[1] + 10), f"shape이 {tuple(r8.shape)}입니다. 입력 뒤에 10개를 붙입니다"
assert torch.equal(r8[:, :enc8["input_ids"].shape[1]], enc8["input_ids"]), "입력은 앞에 그대로 있어야 합니다"
g8 = model.generate(**enc8, max_new_tokens=10, **GREEDY)
assert torch.equal(r8, g8), "기본값을 무력화한 generate와 같아야 합니다(1·2위 로짓 차이가 아주 작은 입력이면 다를 수 있다)"
chat8 = tok.apply_chat_template([{"role": "user", "content": "1 더하기 1은?"}], add_generation_prompt=True,
                                return_dict=True, return_tensors="pt")
r8c = greedy_loop(chat8["input_ids"], 30, tuple(model.generation_config.eos_token_id))
g8c = model.generate(**chat8, max_new_tokens=30, **GREEDY)
assert torch.equal(r8c, g8c), "끝 토큰에서 멈추는 것까지 generate와 같아야 합니다"
print("일치:", torch.equal(r8, g8), torch.equal(r8c, g8c), "/ 대화 답 길이", r8c.shape[1] - chat8["input_ids"].shape[1])
""" + f"""check("q8", q8, "{H('R')}")
"""),
("sol", """
`do_sample=False`는 샘플링만 끈다. 온도·top-k·top-p는 샘플링할 때만 쓰이고, 반복 벌점은 샘플링 여부와 관계없이 앞에 나온 토큰의 로짓을 깎는다. 그래서 답은 `R`이다. `repetition_penalty=1.0`까지 주면 직접 만든 루프와 같다. `generate`는 키·값 캐시로 계산 경로가 달라 로짓이 아주 조금(약 1e-4) 다를 수 있으므로, 이 일치는 매 걸음의 1·2위 로짓 차이가 충분할 때 성립한다. 비교·재현을 할 때는 쓰는 생성 설정을 모두 명시한다.
"""),

("md", """
## 문제 9. 대화 템플릿으로 묻기 (코드)

두 함수를 쓰세요.

1. `chat_prompt(question)`: 사용자 질문 하나를 `tok.apply_chat_template`으로 바꾼 **문자열**을 돌려줍니다(`tokenize=False`, `add_generation_prompt=True`).
2. `ask(question, max_new_tokens=40)`: 같은 템플릿으로 토큰 입력을 만들어(`return_dict=True, return_tensors="pt"`) 그리디로 생성하고(문제 8의 `GREEDY` 설정), **새로 생성한 부분만** 특수 토큰을 빼고 글로 돌려줍니다.

점검은 형식만 봅니다. 답의 내용이 맞는지는 검사하지 않습니다.

<details><summary>힌트</summary>

1. `messages = [{"role": "user", "content": question}]`.
2. `n_in = c["input_ids"].shape[1]`, `tok.decode(out[0, n_in:], skip_special_tokens=True)`.
</details>
"""),
("todo", """
def chat_prompt(question):
    pass   # 작성

def ask(question, max_new_tokens=40):
    pass   # 작성
""", """
def chat_prompt(question):
    messages = [{"role": "user", "content": question}]
    return tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

def ask(question, max_new_tokens=40):
    messages = [{"role": "user", "content": question}]
    c = tok.apply_chat_template(messages, add_generation_prompt=True, return_dict=True, return_tensors="pt")
    out = model.generate(**c, max_new_tokens=max_new_tokens, **GREEDY)
    return tok.decode(out[0, c["input_ids"].shape[1]:], skip_special_tokens=True)   # new tokens only
"""),
("run", """
q9 = "광화문은 어느 도시에 있어? 한 문장으로 답해."
p9 = chat_prompt(q9)
assert isinstance(p9, str), "문자열을 return 하세요(tokenize=False)"
assert "<|im_start|>user\\n" + q9 + "<|im_end|>" in p9, "사용자 차례가 <|im_start|>user … <|im_end|> 형식으로 들어가야 합니다"
assert p9.endswith("<|im_start|>assistant\\n"), "add_generation_prompt=True로 도우미 차례 표시를 붙입니다"
assert p9.startswith("<|im_start|>system\\n"), "Qwen 템플릿은 기본 시스템 문장을 넣습니다"
a9 = ask(q9)
assert isinstance(a9, str) and a9.strip(), "생성한 답을 문자열로 return 하세요"
assert "<|im_end|>" not in a9 and "<|im_start|>" not in a9, "skip_special_tokens=True로 특수 토큰을 뺍니다"
assert not a9.startswith("<|im_start|>") and not a9.startswith("system"), "입력 부분을 빼고 새로 생성한 부분만 decode합니다"
assert len(tok(a9)["input_ids"]) <= 40 + 2, "새로 생성한 토큰(최대 max_new_tokens개)만 decode합니다"
print(repr(a9))
print("통과(형식만 점검. 답이 사실인지는 직접 확인해 보세요)")
"""),
("sol", """
지시 따르기 모델은 정해진 대화 형식으로 미세조정했으므로, 질문도 같은 형식으로 넣어야 질문에 답하고 `<|im_end|>`에서 멈춘다. 템플릿 없이 넣으면 앞 글을 이어 쓰는 동작이 된다. 답이 그럴듯해도 사실과 다를 수 있다(환각). 출력은 확률이 높은 토큰을 이어 붙인 생성물이지 검색 결과가 아니므로, 사실 확인이 필요하면 근거 문서를 함께 넣는다(17장).
"""),

("md", """
## 문제 10. 퍼플렉시티와 선택 기준 (코드 + 사례)

1. `perplexity(text)`를 쓰세요. 문장을 넣어 위치마다 실제 다음 토큰의 음의 로그확률(자연로그)을 직접 계산하고, `(예측 수, 평균 음의 로그확률, 퍼플렉시티, labels= 손실, 총 음의 로그확률)`을 돌려줍니다. 첫 토큰은 채점하지 않습니다.
2. `nll_per_char(text)`를 쓰세요. 총 음의 로그확률을 **채점한 글자 수**(전체 글자 수 − 첫 토큰이 차지한 글자 수)로 나눈 값을 돌려줍니다.
3. 상황마다 고를 것의 기호를 순서대로 이어 `q10`에 적으세요(예: `"GSCR"`).
   - (a) 서술형 답안 100개를 같은 기준으로 채점하고, 다시 돌려도 같은 결과가 나와야 한다
   - (b) 광고 문구 초안을 여러 개 받아 아이디어를 넓히고 싶다
   - (c) 토크나이저가 다른 두 모델이 같은 글을 얼마나 잘 예측하는지 비교한다
   - (d) 회사 규정에 근거해 사실을 정확히 답해야 한다

   기호: `G` 그리디 + 기본값 무력화 명시 / `S` 샘플링(온도 0.7 안팎, top-p 0.8~0.95, 시드 기록) / `C` 같은 범위의 글자당 음의 로그확률 / `R` 작은 LLM 단독으로 쓰지 않고 근거 문서를 찾아 함께 넣는다

<details><summary>힌트</summary>

1. `e = tok(text, return_tensors="pt")`, `o = model(**e, labels=e["input_ids"])`, `logp = torch.log_softmax(o.logits[0, :-1], dim=-1)`, `nll = -logp[torch.arange(L - 1), ids[0, 1:]]`.
2. 첫 토큰의 글자 수는 `len(tok.decode(ids[:1]))`.
3. 원고 16-12절 선택 기준표.
</details>
"""),
("todo", """
def perplexity(text):
    pass   # 작성

def nll_per_char(text):
    pass   # 작성

q10 = None
""", """
def perplexity(text):
    e = tok(text, return_tensors="pt")
    ids = e["input_ids"]
    with torch.no_grad():
        o = model(**e, labels=ids)
    logp = torch.log_softmax(o.logits[0, :-1], dim=-1)          # positions 0 .. L-2
    nll = -logp[torch.arange(ids.shape[1] - 1), ids[0, 1:]]      # tokens 1 .. L-1
    mean = float(nll.mean())
    return len(nll), mean, math.exp(mean), float(o.loss), float(nll.sum())

def nll_per_char(text):
    ids = tok(text)["input_ids"]
    total = perplexity(text)[4]
    scored = len(text) - len(tok.decode(ids[:1]))                # the first token is not scored
    return total / scored

q10 = "GSCR"
"""),
("run", """
s10 = "오늘은 날씨가 맑아서 공원에 산책을 다녀왔다."
r10 = perplexity(s10)
assert r10 is not None and len(r10) == 5, "다섯 값을 return 하세요"
n10, mean10, ppl10, loss10, total10 = r10
assert n10 == len(tok(s10)["input_ids"]) - 1, f"예측 수가 {n10}입니다. 토큰 수 - 1"
assert abs(mean10 - loss10) < 1e-4, f"직접 계산한 평균 {mean10:.4f}와 labels= 손실 {loss10:.4f}이 같아야 합니다"
assert abs(ppl10 - math.exp(mean10)) < 1e-6 * ppl10 and abs(total10 - mean10 * n10) < 1e-3, "PPL = exp(평균), 총합 = 평균 × 예측 수"
shuffled = "다녀왔다. 산책을 공원에 맑아서 날씨가 오늘은"
assert perplexity(shuffled)[2] > ppl10, "단어를 섞은 문장의 퍼플렉시티가 더 커야 합니다(원고 16-9절)"
c10 = nll_per_char(s10)
assert c10 is not None, "nll_per_char: 결과를 return 하세요"
assert abs(c10 - total10 / (len(s10) - len(tok.decode(tok(s10)["input_ids"][:1])))) < 1e-9, "총합을 채점한 글자 수로 나눕니다"
print(f"예측 {n10}, 평균 {mean10:.4f}, PPL {ppl10:.1f}, 글자당 {c10:.3f}나트 = {c10 / math.log(2):.3f}비트")
""" + f"""check("q10", q10, "{H('GSCR')}")
"""),
("sol", """
1. 퍼플렉시티는 평균 음의 로그확률의 지수이고, transformers의 `labels=` 손실이 바로 그 평균이다. Qwen은 시작 토큰이 없어 첫 토큰을 채점하지 않으므로 예측 수는 토큰 수 − 1이다. 균등 분포 모델의 퍼플렉시티는 모델이 점수를 내는 칸 수 V(임베딩 행 수)이고, 낮을수록 그 글을 잘 예측한 것이다. 다만 사실성이나 유용성은 재지 않는다.
2. 토큰당 평균은 분모가 토크나이저에 달려 있어, 토크나이저가 다른 모델끼리는 그대로 비교할 수 없다. 같은 글을 같은 범위로 채점해 글자 수(또는 바이트 수)로 나누면 분모가 토크나이저와 무관해진다.
3. (a) 같은 입력에 같은 답 → `G`(모델의 `generation_config`가 반복 벌점 등을 켜 둘 수 있으므로 명시한다). (b) 다양한 문장 → `S`. (c) 토크나이저가 다르다 → `C`. (d) 사실을 정확히 → `R`(확률이 높은 글이 사실은 아니다, 17장).
"""),

("md", """
## 마무리

- [ ] Restart & Run All로 모든 점검 셀이 "통과"를 출력한다.
- [ ] 문제 6의 `stable_softmax`에서 최댓값 빼기를 지우고, 큰 점수 점검이 실패하는 것을 확인했다.
- [ ] 문제 8의 `GREEDY`에서 `repetition_penalty=1.0`을 빼고 실행해, 직접 만든 루프와 결과가 달라지는지 확인했다(원고 16-7절의 기본값 함정).
- [ ] 문제 9의 `ask`를 템플릿 없이(`tok(question, return_tensors="pt")`) 바꿔 생성해 보고, 끝 토큰에서 멈추는지 비교했다.
- [ ] 원고 16-12절 선택 기준표의 다섯 줄을 내 말로 다시 적어 두었다.

다음 장(17장)에서는 문서를 찾아 근거로 함께 넣어, 작은 모델의 환각을 줄이는 방법을 다룬다.
"""),
]
