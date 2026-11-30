"""Chapter 18 design measurement: format LoRA with controls (run: HF_HUB_OFFLINE=1 PYTHONUTF8=1 python probe_lora.py out.jsonl).

Fictional place data (no wiki text). Conditions: base x3 prompts, LoRA A (year-only question form) seeds 0-2,
LoRA B (two answer forms + two refusal forms) seeds 0-2, LoRA A 1 epoch seed 0. Four eval sets.
One model process at a time; batched left-padded greedy generation (17장 greedy_args, max_new_tokens=48).
"""
import json, os, random, re, sys, time, torch, psutil
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

torch.set_num_threads(4)
NAME = "Qwen/Qwen2.5-0.5B-Instruct"
OUT = sys.argv[1]
tok = AutoTokenizer.from_pretrained(NAME)
tok.padding_side = "left"
GREEDY = dict(do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)

SYSTEM = "아래 자료만 근거로 한국어 한 문장으로 답하고, 근거 번호를 [1]처럼 붙여라. 자료에 답이 없으면 '자료에 없음'이라고만 답하라."
SYSTEM2 = "아래 자료만 근거로 한국어 한 문장으로 답하라. 자료에 답이 없으면 '자료에 없음'이라고만 답하라."
PLACES = ["가온시", "나래읍", "다솜면", "라온군", "마루동", "바른시", "사랑읍", "아름면", "여울군", "하늘동", "누리시", "보람읍", "소담면", "새벽군", "은하동", "푸른시"]
KINDS = [("도서관", "문을 열었다", "개관했다"), ("다리", "놓였다", "완공됐다"), ("시장", "처음 열렸다", "개장했다"), ("학교", "세워졌다", "개교했다")]
PEOPLE = ["김도윤", "이서아", "박하준", "최지우", "정예린", "강민재", "조수아", "윤시우"]
Q = {"year": "{pl}의 {kd}이(가) 언제 생겼어?", "who": "{pl}의 {kd}을(를) 처음 제안한 사람은 누구야?",
     "ref1": "{pl}의 {kd}을(를) 설계한 사람은 누구야?", "ref2": "{pl}의 {kd}의 규모는 얼마야?",
     "year_p": "{pl}의 {kd}은(는) 몇 년도에 생겼어?", "ref_p": "{pl}의 {kd}을(를) 운영하는 곳은 어디야?"}


def make(seed, plan, frame=1):
    """plan: list of question kinds. Returns items with 3 passages (distinct places), one gold."""
    r = random.Random(seed)
    items = []
    for qk in plan:
        trio = r.sample(PLACES, 3)
        facts = []
        for pl in trio:
            kd, v1, v2 = r.choice(KINDS)
            facts.append(dict(pl=pl, kd=kd, v1=v1, v2=v2, year=f"{r.randint(1950, 2015)}년", who=r.choice(PEOPLE)))
        if frame == 1:
            passages = [f"{f['pl']}의 {f['kd']}은(는) {f['year']}에 {f['v1']}. 이 {f['kd']}은(는) {f['who']}이(가) 처음 제안했다." for f in facts]
        else:
            passages = [f"{f['year']}, {f['pl']}의 {f['kd']}이(가) {f['v2']}. 처음 제안한 사람은 {f['who']}이다." for f in facts]
        g = r.randrange(3)
        f = facts[g]
        q = Q[qk].format(pl=f["pl"], kd=f["kd"])
        if qk in ("year", "year_p"):
            ans, target = f["year"].replace("년", ""), f"{f['year']}입니다. [{g + 1}]"
        elif qk == "who":
            ans, target = f["who"], f"{f['who']}입니다. [{g + 1}]"
        else:
            ans, target, g = None, "자료에 없음", None
        items.append(dict(passages=passages, question=q, answer=ans, target=target, gold=g, kind=qk))
    r.shuffle(items)
    return items


def msgs(it, system):
    src = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(it["passages"], start=1))
    return [{"role": "system", "content": system}, {"role": "user", "content": f"자료:\n{src}\n\n질문: {it['question']}"}]


TRAIN_A = make(1, ["year"] * 30 + ["ref1"] * 10)
TRAIN_B = make(1, ["year"] * 15 + ["who"] * 15 + ["ref1"] * 5 + ["ref2"] * 5)
EVALS = {"ID": make(99, ["year"] * 14 + ["ref1"] * 6),
         "OOD-Q": make(98, ["who"] * 10 + ["ref2"] * 4),
         "OOD-P": make(97, ["year_p"] * 8 + ["ref_p"] * 4),
         "OOD-F": make(96, ["year"] * 8 + ["ref1"] * 4, frame=2)}
key = lambda it: (it["question"], tuple(it["passages"]))
train_keys = {key(i) for i in TRAIN_A + TRAIN_B}
overlap = {n: sum(key(i) in train_keys for i in s) for n, s in EVALS.items()}


def contains(text, a):
    i = text.find(a)
    while i != -1:
        b = text[i - 1] if i > 0 else " "
        c = text[i + len(a)] if i + len(a) < len(text) else " "
        if not b.isdigit() and not c.isdigit():
            return True
        i = text.find(a, i + 1)
    return False


def generate(m, items, system, bs=8):
    outs = []
    for k in range(0, len(items), bs):
        batch = items[k:k + bs]
        texts = [tok.apply_chat_template(msgs(it, system), add_generation_prompt=True, tokenize=False) for it in batch]
        enc = tok(texts, return_tensors="pt", padding=True)
        with torch.no_grad():
            o = m.generate(**enc, max_new_tokens=48, **GREEDY)
        outs += [tok.decode(x[enc["input_ids"].shape[1]:], skip_special_tokens=True).strip() for x in o]
    return outs


def classify(items, outs):
    d = dict(ans_n=0, ans_correct=0, ans_refused=0, ans_wrong=0, cite=0, cite_right=0, ref_n=0, ref_ok=0, ref_answered=0)
    for it, a in zip(items, outs):
        refused = "자료에 없음" in a
        if it["answer"] is None:
            d["ref_n"] += 1
            d["ref_ok" if refused else "ref_answered"] += 1
        else:
            d["ans_n"] += 1
            if contains(a, it["answer"]):
                d["ans_correct"] += 1
            elif refused:
                d["ans_refused"] += 1
            else:
                d["ans_wrong"] += 1
            d["cite"] += bool(re.search(r"\[[1-3]\]", a))
            d["cite_right"] += (f"[{it['gold'] + 1}]" in a)
    return d


def evaluate(m, system, tag, extra=None):
    res = {}
    samples = {}
    for n, s in EVALS.items():
        t0 = time.time()
        outs = generate(m, s, system)
        res[n] = classify(s, outs)
        res[n]["sec"] = round(time.time() - t0, 1)
        samples[n] = outs[:4]
    rec = dict(cond=tag, **(extra or {}), res=res, samples=samples)
    with open(OUT, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(tag, {n: (v["ans_correct"], v["ans_n"], v["ref_ok"], v["ref_n"]) for n, v in res.items()}, flush=True)


def shot(it):
    src = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(it["passages"], start=1))
    return f"자료:\n{src}\n\n질문: {it['question']}\n답: {it['target']}"


def load():
    return AutoModelForCausalLM.from_pretrained(NAME, dtype=torch.float32)


def train(seed, data, epochs):
    torch.manual_seed(seed)
    model = load()
    pm = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, target_modules=["q_proj", "v_proj"], lora_dropout=0.0, task_type="CAUSAL_LM"))
    opt = torch.optim.AdamW([p for p in pm.parameters() if p.requires_grad], lr=2e-4)
    pm.train()
    data = list(data)
    t0 = time.time()
    losses = []
    for ep in range(epochs):
        random.Random(seed * 100 + ep).shuffle(data)
        tot = 0.0
        for it in data:
            prompt = tok.apply_chat_template(msgs(it, SYSTEM), add_generation_prompt=True, tokenize=False)
            p_ids = tok(prompt, return_tensors="pt").input_ids
            a_ids = tok(it["target"] + "<|im_end|>", return_tensors="pt").input_ids
            ids = torch.cat([p_ids, a_ids], dim=1)
            labels = ids.clone()
            labels[:, :p_ids.shape[1]] = -100
            loss = pm(ids, labels=labels).loss
            loss.backward(); opt.step(); opt.zero_grad()
            tot += loss.item()
        losses.append(round(tot / len(data), 4))
    sec = round(time.time() - t0, 1)
    peak = round(psutil.Process(os.getpid()).memory_info().peak_wset / 1e9, 2)
    pm.eval()
    return pm, dict(train_sec=sec, epoch_loss=losses, peak_gb=peak)


if __name__ == "__main__":
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(dict(cond="meta", overlap=overlap, sizes={n: len(s) for n, s in EVALS.items()}, train=[len(TRAIN_A), len(TRAIN_B)])) + "\n")
    print("overlap with train", overlap, flush=True)
    base = load().eval()
    evaluate(base, SYSTEM, "base SYSTEM")
    evaluate(base, SYSTEM2, "base SYSTEM2")
    ex_a = next(i for i in TRAIN_A if i["answer"]); ex_r = next(i for i in TRAIN_A if i["answer"] is None)
    evaluate(base, SYSTEM + "\n\n예시 1\n" + shot(ex_a) + "\n\n예시 2\n" + shot(ex_r), "base SYSTEM+2shot")
    del base
    for seed in (0, 1, 2):
        pm, info = train(seed, TRAIN_A, 3); evaluate(pm, SYSTEM, f"LoRA-A 3ep seed{seed}", info); del pm
    pm, info = train(0, TRAIN_A, 1); evaluate(pm, SYSTEM, "LoRA-A 1ep seed0", info); del pm
    for seed in (0, 1, 2):
        pm, info = train(seed, TRAIN_B, 3); evaluate(pm, SYSTEM, f"LoRA-B 3ep seed{seed}", info); del pm
    print("done", flush=True)
