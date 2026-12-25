CELLS = [
    ("md", """# 46장 · 이 데이터는 어디서 왔을까
지어낸 문의 기록과 scikit-learn에 든 손글씨 숫자를 쓴다. 새로 내려받는 파일은 없다. 본문의 표에 합성의 합성인 S3을 하나 더했다."""),
    ("run", """import hashlib, json, re
rows = [
    ("R1", "문의함", "동의", "결제가 두 번 됐어요", "결제", "u1"),
    ("R2", "문의함", "동의", "결제가 두번 됐어요!", "결제", "u1"),
    ("R3", "문의함", "동의", "비밀번호를 잊어버렸어요", "계정", "u2"),
    ("R4", "문의함", "거부", "환불은 언제 되나요", "결제", "u3"),
    ("R5", "공개 게시판", "미확인", "앱이 자꾸 꺼져요", "오류", "u4"),
    ("R6", "문의함", "동의", "로그인이 안 돼요", "계정", "u5"),
    ("R7", "문의함", "동의", "로그인이 안 돼요", "오류", "u6"),
    ("R8", "문의함", "동의", "영상이 재생되지 않아요", "오류", "u7"),
    ("S1", "합성:R1", "원본을 따름", "카드 결제가 두 번 처리됐어요", "결제", "u1"),
    ("S2", "합성:R4", "원본을 따름", "환불 날짜를 알려 주세요", "결제", "u3"),
    ("S3", "합성:S2", "원본을 따름", "돈이 돌아오는 날이 궁금해요", "결제", "u3"),
]
keys = ("id", "source", "terms", "text", "label", "person")
data = [dict(zip(keys, r)) for r in rows]
by_id = {d["id"]: d for d in data}

def parent(d):
    return d["source"].split(":")[1] if d["source"].startswith("합성:") else None
print(len(data), "행")"""),
    ("md", "## 1. 맨 처음 원본 찾기\n행 번호를 받아 합성을 계속 거슬러 올라간 맨 처음 원본의 번호를 반환한다. 합성이 아니면 자기 번호다. `by_id`와 `parent`를 쓴다."),
    ("todo", "def origin(row_id):\n    return ...", "def origin(row_id):\n    p = parent(by_id[row_id])\n    return origin(p) if p else row_id"),
    ("run", """assert [origin(i) for i in ("R1", "S1", "S2", "S3")] == ["R1", "R1", "R4", "R4"]
print("통과")"""),
    ("md", "## 2. 쓸 수 있는 행\n맨 처음 원본의 사용 조건이 “동의”인 행 번호만 원래 순서대로 리스트로 반환한다."),
    ("todo", "def usable_ids(data):\n    return ...", "def usable_ids(data):\n    return [d[\"id\"] for d in data if by_id[origin(d[\"id\"])][\"terms\"] == \"동의\"]"),
    ("run", """assert usable_ids(data) == ["R1", "R2", "R3", "R6", "R7", "R8", "S1"]
kept = [by_id[i] for i in usable_ids(data)]
print("통과 | 제외", [d["id"] for d in data if d not in kept])"""),
    ("sol", "S3은 바로 위 S2만 보면 “원본을 따름”이다. 끝까지 올라가야 R4의 거부를 만난다. R5는 미확인이라 빠졌으므로 거부한 R4와 이유를 나눠 적는다."),
    ("md", "## 3. 자카드 유사도\n이미 정규화한 두 글을 받아 두 글자 조각 집합의 (공통 개수) / (전체 종류 수)를 반환한다. 두 글 모두 두 글자 이상이라고 가정한다."),
    ("todo", "def jaccard(a, b):\n    return ...", "def jaccard(a, b):\n    A = {a[i:i + 2] for i in range(len(a) - 1)}\n    B = {b[i:i + 2] for i in range(len(b) - 1)}\n    return len(A & B) / len(A | B)"),
    ("run", """assert abs(jaccard("결제됨", "결제함") - 1 / 3) < 1e-9 and jaccard("환불", "환불") == 1 and jaccard("환불", "교환") == 0
def normal(text):
    return re.sub(r"[^0-9a-z가-힣]", "", text.lower())
assert jaccard(normal("결제가 두 번 됐어요"), normal("결제가 두번 됐어요!")) == 1
print("통과")"""),
    ("md", "## 4. 묶음 단위로 나누기\n`group`은 {행 번호: 묶음 이름}, `test_groups`는 평가에 보낼 묶음 이름의 집합이다. (훈련 행 번호 목록, 평가 행 번호 목록)을 반환한다."),
    ("todo", "def split_by_group(group, test_groups):\n    return ...", "def split_by_group(group, test_groups):\n    train = [i for i, g in group.items() if g not in test_groups]\n    test = [i for i, g in group.items() if g in test_groups]\n    return train, test"),
    ("run", """group = {"R1": "가", "R2": "가", "R3": "나", "R6": "다", "R7": "다", "R8": "라", "S1": "가"}
train, test = split_by_group(group, {"다", "라"})
assert train == ["R1", "R2", "R3", "S1"] and test == ["R6", "R7", "R8"]
assert not {group[i] for i in train} & {group[i] for i in test}
print("통과")"""),
    ("md", "## 5. 라벨 충돌 찾기\n정규화한 글은 같은데 라벨이 두 종류 이상인 글의 집합을 반환한다. `normal`을 쓴다."),
    ("todo", "def conflicts(items):\n    labels = {}\n    for d in items:\n        labels.setdefault(normal(d[\"text\"]), set()).add(d[\"label\"])\n    return ...", "def conflicts(items):\n    labels = {}\n    for d in items:\n        labels.setdefault(normal(d[\"text\"]), set()).add(d[\"label\"])\n    return {t for t, s in labels.items() if len(s) > 1}"),
    ("run", """assert conflicts(kept) == {"로그인이안돼요"}
assert conflicts([kept[0], kept[1]]) == set()        # 라벨이 같은 중복은 충돌이 아니다
print("통과")"""),
    ("md", "## 6. 삭제 요청 처리\n`items`에서 `person`의 행과, 지워진 행에서 만들어진 합성 행을 모두 뺀 목록을 반환한다. 합성의 합성도 빠져야 한다. 합성 행에 적힌 사람 이름은 믿지 말고 `origin`으로 판단한다."),
    ("todo", "def forget(items, person):\n    return ...", "def forget(items, person):\n    return [d for d in items if by_id[origin(d[\"id\"])][\"person\"] != person]"),
    ("run", """by_id["S3"]["person"] = "모름"                        # 합성 과정에서 이름이 사라진 경우
left = forget(data, "u3")
assert [d["id"] for d in left] == ["R1", "R2", "R3", "R5", "R6", "R7", "R8", "S1"]
def version(items):
    body = json.dumps(sorted(items, key=lambda d: d["id"]), ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()[:8]
assert version(data) == version(data[::-1]) and version(data) != version(left)
print("통과 | 삭제 전", version(data), "삭제 후", version(left))"""),
    ("sol", "버전 이름은 무엇이 바뀌었는지 말해 주지 않는다. “u3의 삭제 요청, R4와 합성 S2·S3 제외”라는 이유와 이전 버전으로 학습한 모델 목록을 함께 남긴다."),
    ("md", """## 7. 합성 데이터의 원본이 새었을까
`train_source`와 `test_source`는 각 행이 어느 원본 사진에서 왔는지 적은 번호 목록이다. 원본 자신도 자기 번호를 적는다. 평가 행 가운데 같은 원본이 훈련에도 있는 행의 비율을 반환한다."""),
    ("todo", "def leaked_share(train_source, test_source):\n    return ...", "def leaked_share(train_source, test_source):\n    seen = set(train_source)\n    return sum(s in seen for s in test_source) / len(test_source)"),
    ("run", """assert leaked_share([1, 1, 2], [1, 3]) == 0.5
import numpy as np
from sklearn.datasets import load_digits
from sklearn.neighbors import KNeighborsClassifier
digits = load_digits()
X, y = digits.data / 16.0, digits.target
rng = np.random.default_rng(1)
real = rng.permutation(len(y))[:200]
noisy = lambda idx: np.clip(X[idx] + rng.normal(0, 0.15, (len(idx), 64)), 0, 1)

source = np.r_[real, np.repeat(real, 4)]                       # 불린 뒤 나눔
allX = np.vstack([X[real], noisy(np.repeat(real, 4))])
p = rng.permutation(1000)
te, tr = p[:200], p[200:]
a = KNeighborsClassifier(1).fit(allX[tr], y[source[tr]]).score(allX[te], y[source[te]])
print("불린 뒤 나눔 | 새어 나간 비율", round(leaked_share(source[tr].tolist(), source[te].tolist()), 3), "| 점수", round(a, 3))

tr0, te0 = real[:160], real[160:]                              # 나눈 뒤 불림
src = np.r_[tr0, np.repeat(tr0, 4)]
b = KNeighborsClassifier(1).fit(np.vstack([X[tr0], noisy(np.repeat(tr0, 4))]), y[src]).score(X[te0], y[te0])
assert leaked_share(src.tolist(), te0.tolist()) == 0
print("나눈 뒤 불림 | 새어 나간 비율 0.0 | 점수", round(b, 3))
print("통과")"""),
    ("sol", "점수만 보면 누수가 있는 쪽이 더 좋아 보인다. 원본 번호를 남겨 두면 점수를 의심하기 전에 새어 나간 비율을 셀 수 있다. 번호가 없으면 이 검사를 할 수 없다."),
    ("md", """## 8. 데이터 카드 검사
필수 항목 중 비어 있는 이름의 목록을 순서대로 반환한다. 빈 문자열, 공백뿐인 문자열, None, 없는 키를 모두 빈칸으로 본다. “모름”이라고 적은 값은 빈칸이 아니다. 값은 모두 문자열이라고 가정한다."""),
    ("todo", "REQUIRED = (\"출처\", \"사용 조건\", \"중복\", \"버전\", \"분할 근거\", \"알려진 한계\")\ndef missing(card):\n    return ...", "REQUIRED = (\"출처\", \"사용 조건\", \"중복\", \"버전\", \"분할 근거\", \"알려진 한계\")\ndef missing(card):\n    return [k for k in REQUIRED if not (card.get(k) or \"\").strip()]"),
    ("run", """card = {"출처": "문의함과 공개 게시판, 연습용으로 지어냄", "사용 조건": "맨 처음 원본의 동의가 확인된 행만", "중복": " ",
        "버전": version(kept), "분할 근거": None}
assert missing(card) == ["중복", "분할 근거", "알려진 한계"]
card.update({"중복": "정규화 뒤 같은 글 2쌍을 각각 한 묶음으로 둠", "분할 근거": "사람·원본·닮은 글을 묶은 단위", "알려진 한계": "모름"})
assert missing(card) == []
print("통과")
print(json.dumps(card, ensure_ascii=False, indent=1))"""),
    ("sol", "검사를 통과해도 “알려진 한계: 모름”은 좋은 카드가 아니다. 다만 빈칸과 달리 아직 조사하지 않았다는 사실이 드러난다. 이 데이터라면 “열한 행뿐이고 지어낸 글이라 실제 문의 분포를 말할 수 없다”로 고칠 수 있다."),
    ("md", "## 9. 내 데이터로 카드 쓰기\n지금까지 사용한 데이터 하나를 골라 필수 항목을 채운다. 다른 사람에게 보여 주고 어떤 용도에 쓰면 안 되는지 답할 수 있는지 확인한다."),
]
