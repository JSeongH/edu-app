"""퀴즈 검사(docs/02_품질기준.md G4-1~G4-4, G11-2).

    python -I -X utf8 tools/check_quiz.py ch04                  # 한 장
    python -I -X utf8 tools/check_quiz.py                       # 웹 변환을 마친 모든 장
    python -I -X utf8 tools/check_quiz.py ch04 --accept-wording # 뜻은 그대로, 표현만 고친 문항의 해시 갱신

검사
- 형식: id(chNN-iNN/eNN)·중복, type별 choices·answer, 해설·근거 유무
- 분량: 절 중간 문항은 절마다 2개 이하, 과목 언어 코드가 있는 절마다 1개 이상.
  장 끝은 8~12개, mcq·ox·blank 각 1개 이상. Bash는 제한된 실행기 특성상 predict 선택 가능
- 자리: 절 중간 문항마다 원고에 ::quiz{id="…"}가 그 절 안에 정확히 한 번. 원고의 지시자는 모두 문항이 있어야 한다
- 근거: source.quote가 section 절 안에 글자 그대로 있다
- predict: code를 새 프로세스에서 실행한 출력이 정답 보기와 같고, 다른 보기와는 다르다("오류가 난다"는 예외 발생).
  AI는 Python, C는 C17로 빌드한 실행 파일, JS는 tools/run_js_predict.mjs에서 실행한다.
- 목표: 프런트매터 objectives 중 check: quiz는 문항 1개 이상, check: notebook(ai)은 실습 노트북에 빈칸 셀이 있다.
  check: exercise는 문제 파일마다 /* TODO */가 있다(count: N이면 정확히 N개).
- rev: quiz.lock.json과 내용 해시가 다른데 rev가 그대로면 실패. rev를 올리면 잠금을 갱신한다

과목은 환경 변수 EDU_SUBJECT(기본 ai)로 고른다: content/<과목>, site/public/notebooks/<과목>/문제.
content/<과목>이 없으면 멈춘다.
"""
import hashlib, html, json, os, re, shutil, subprocess, sys
from pathlib import Path

import yaml

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parents[1]


def subject():
    """과목(J1): 환경 변수 EDU_SUBJECT, 기본 ai. 이름이 이상하거나 content/<과목>이 없으면 멈춘다."""
    s = os.environ.get("EDU_SUBJECT") or "ai"
    if not re.fullmatch(r"[a-z][a-z0-9_-]*", s):
        sys.exit(f"[과목 오류] EDU_SUBJECT={s!r}: 과목 이름은 영문 소문자·숫자·-·_만 쓴다")
    if not (ROOT / "content" / s).is_dir():
        sys.exit(f"[과목 없음] EDU_SUBJECT={s}: content/{s} 폴더가 없다")
    return s


SUBJECT = subject()
CONTENT = ROOT / "content" / SUBJECT
QUIZ = CONTENT / "quiz"
LOCK = QUIZ / "quiz.lock.json"
NOTEBOOKS = ROOT / "site" / "public" / "notebooks" / SUBJECT / "문제"
# 과목 언어: site/scripts/subjects.mjs의 lang과 같다(ai만 python, 목록에 없는 시험 과목은 js)
LANG = {"ai": "python", "c": "c", "dsa": "c", "terminal-git": "bash", "linux": "bash", "docker": "bash", "claude": "bash", "netsec": "python", "cs": "python", "arch": "python"}.get(SUBJECT, "js")
if LANG in {"c", "bash"}:
    # Python's isolated mode excludes the script directory from imports.
    sys.path.insert(0, str(ROOT / "tools"))
    if LANG == "c":
        from check_c_snippets import run_c
    else:
        from check_bash_snippets import run_bash_predict

CODE_FENCE = re.compile(rf"^ {{0,3}}(?:`{{3,}}|~{{3,}}){LANG}(?:[ \t]|$)", re.M)
EXERCISES = (ROOT / "site" / "public" if LANG == "c" else ROOT) / "exercises" / SUBJECT
EXERCISE_EXTENSIONS = "c" if LANG == "c" else "sh" if LANG == "bash" else "mjs|js|html"
EXERCISE_FILE = re.compile(rf"^문제\d+\.({EXERCISE_EXTENSIONS})$")
TYPES = {"mcq", "ox", "blank", "predict"}
ERROR_CHOICE = "오류가 난다"
NO_INLINE = ("목표", "선택 기준표", "실습과 문제", "공식 문서", "자주 나는 문제")

problems = []


def bad(ch, msg):
    problems.append(f"[{ch}] {msg}")


def load_chapter(ch):
    path = next(CONTENT.glob(f"{ch}_*.md"))
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    front = yaml.safe_load(m.group(1)) if m else {}
    body = text[m.end():] if m else text
    sections, cur, buf = {}, None, []
    for line in body.splitlines():
        h = re.match(r"^## (\d+-\d+)\. ", line)
        if h:
            if cur:
                sections[cur] = "\n".join(buf)
            cur, buf = h.group(1), [line]
        elif cur:
            buf.append(line)
    if cur:
        sections[cur] = "\n".join(buf)
    return path, front, body, sections


def content_hash(q):
    keep = {k: q.get(k) for k in ("type", "prompt", "code", "choices", "answer")}
    return hashlib.sha256(json.dumps(keep, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]


def run_predict(code):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-c", code], capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    return r.returncode, r.stdout.strip(), r.stderr.strip().splitlines()[-1:] if r.stderr else []


def run_predict_js(codes):
    """JS 과목: 코드 목록을 tools/run_js_predict.mjs에 한 번에 넘긴다(Node .mjs 모듈 격리 실행, check_js_snippets와 같은 조건).
    반환: 코드마다 (종료 코드 또는 None, 출력, [오류 줄], 실패 사유 또는 None)."""
    node = shutil.which("node")
    if not node:
        sys.exit("[node 없음] JS 과목 predict 실행에는 PATH의 node가 필요하다")
    r = subprocess.run([node, str(ROOT / "tools" / "run_js_predict.mjs")], input=json.dumps(codes), capture_output=True,
                       text=True, encoding="utf-8", timeout=60 + 15 * len(codes))
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    if r.returncode != 0 or not lines:
        sys.exit(f"[predict 실행기 오류] 종료 {r.returncode}\n{r.stdout}{r.stderr}")
    out = []
    for x in json.loads(lines[-1]):
        why = x["err"] if x["blocked"] else "시간 초과(10초 안에 끝나지 않음)" if x["timedOut"] else None
        out.append((x["status"], x["out"].strip(), [x["err"]] if x["err"] else [], why))
    return out


def judge_predict(ch, qid, choices, ans, code, out, err, why=None):
    want = str(choices[ans]).strip()
    if why:
        bad(ch, f"{qid}: 실행 실패 {why}")
    elif want == ERROR_CHOICE:
        if code == 0:
            bad(ch, f"{qid}: 정답이 '{ERROR_CHOICE}'인데 오류 없이 실행됨: {out}")
    elif code != 0:
        bad(ch, f"{qid}: 실행 오류 {err}")
    elif out != want:
        bad(ch, f"{qid}: 실행 출력 {out!r} ≠ 정답 보기 {want!r}")
    elif sum(str(c).strip() == out for c in choices) != 1:
        bad(ch, f"{qid}: 실행 출력과 같은 보기가 둘 이상")


def normalize_source(text):
    """Compare quote text while ignoring Markdown/HTML inline presentation."""
    text = html.unescape(text)
    text = re.sub(r"</?code[^>]*>", "", text, flags=re.I)
    text = text.replace("`", "")
    return re.sub(r"\s+", " ", text).strip()


def check_exercise(ch, i, o):
    """Check that each exercise template exists and has a TODO marker."""
    d = EXERCISES / ch
    rel = d.relative_to(ROOT).as_posix()
    files = sorted(p for p in d.iterdir() if EXERCISE_FILE.match(p.name)) if d.is_dir() else []
    if not files:
        bad(ch, f"목표 {i}: 실습 원본 {rel}/문제NN.({EXERCISE_EXTENSIONS})이 없다")
        return
    want = o.get("count")
    if want is not None and (not isinstance(want, int) or len(files) != want):
        bad(ch, f"목표 {i}: 실습 문제 {len(files)}개 ≠ count {want}")
    for p in files:
        todo = "# TODO" if LANG == "bash" else "/* TODO */"
        if todo not in p.read_text(encoding="utf-8"):
            bad(ch, f"목표 {i}: 실습 원본 {rel}/{p.name}에 /* TODO */ 빈칸이 없다")


def check(ch, lock, accept):
    path, front, body, sections = load_chapter(ch)
    qfile = QUIZ / f"{ch}.yaml"
    if not qfile.exists():
        bad(ch, f"{qfile.name} 없음")
        return
    items = yaml.safe_load(qfile.read_text(encoding="utf-8")) or []
    ids = [q.get("id") for q in items]
    for d in {i for i in ids if ids.count(i) > 1}:
        bad(ch, f"id 중복 {d}")

    objectives = front.get("objectives") or []
    covered = set()
    js_pending = []
    for q in items:
        qid = q.get("id", "?")
        if not re.fullmatch(rf"{ch}-[ie]\d\d", str(qid)):
            bad(ch, f"{qid}: id 형식은 {ch}-iNN(절 중간) 또는 {ch}-eNN(장 끝)")
        place = q.get("placement")
        if (place == "inline") != str(qid).startswith(f"{ch}-i") or place not in ("inline", "end"):
            bad(ch, f"{qid}: placement와 id 접두어가 맞지 않음")
        t = q.get("type")
        if t not in TYPES:
            bad(ch, f"{qid}: type {t}")
            continue
        for key in ("rev", "section", "objective", "prompt", "explanation", "source"):
            if not q.get(key):
                bad(ch, f"{qid}: {key} 없음")
        ans, choices = q.get("answer"), q.get("choices")
        if t in ("mcq", "predict"):
            if not isinstance(choices, list) or len(choices) < 2 or not isinstance(ans, int) or not 0 <= ans < len(choices):
                bad(ch, f"{qid}: 보기 2개 이상과 0부터 센 정답 번호가 필요")
            elif len(set(map(str, choices))) != len(choices):
                bad(ch, f"{qid}: 같은 보기가 있다")
        if t == "ox" and (choices or not isinstance(ans, bool)):
            bad(ch, f"{qid}: ox는 보기 없이 answer: true|false")
        if t == "blank" and (not isinstance(ans, list) or not ans or choices):
            bad(ch, f"{qid}: blank는 보기 없이 answer: [허용 답 목록]")
        if t == "predict" and not q.get("code"):
            bad(ch, f"{qid}: predict에는 code가 필요")

        sec = str(q.get("section"))
        quote = (q.get("source") or {}).get("quote", "")
        if sec not in sections:
            bad(ch, f"{qid}: 절 {sec}이 원고에 없다")
        elif normalize_source(quote) not in normalize_source(sections[sec]):
            bad(ch, f"{qid}: 근거 문장이 {sec}절 안에 글자 그대로 없다: {quote[:40]}…")

        obj = q.get("objective")
        if not isinstance(obj, int) or not 1 <= obj <= len(objectives):
            bad(ch, f"{qid}: objective {obj}가 목표 범위 밖")
        else:
            covered.add(obj)

        if place == "inline":
            marker = f'::quiz{{id="{qid}"}}'
            if body.count(marker) != 1:
                bad(ch, f"{qid}: 원고에 {marker}가 {body.count(marker)}번 있다(정확히 1번)")
            elif sec in sections and marker not in sections[sec]:
                bad(ch, f"{qid}: {marker}가 {sec}절 밖에 있다")

        if t == "predict" and q.get("code") and isinstance(ans, int) and isinstance(choices, list) and 0 <= ans < len(choices):
            if LANG == "python":
                judge_predict(ch, qid, choices, ans, *run_predict(q["code"]))
            elif LANG == "c":
                status, output, errors, failure = run_c(q["code"])
                judge_predict(ch, qid, choices, ans, status, output.strip(), errors, failure)
            elif LANG == "bash":
                code, output, errors, failure = run_bash_predict(q["code"])
                judge_predict(ch, qid, choices, ans, code, output.strip(), errors, failure)
            else:
                js_pending.append((qid, choices, ans, q["code"]))

        h = content_hash(q)
        old = lock.get(qid)
        if old is None or q.get("rev", 0) > old["rev"] or (accept and old["hash"] != h):
            lock[qid] = {"rev": q.get("rev"), "hash": h}
        elif old["hash"] != h and q.get("rev") == old["rev"]:
            bad(ch, f"{qid}: 내용이 바뀌었는데 rev가 {old['rev']} 그대로다(뜻이 바뀌면 rev를 올리고, 표현만 고쳤으면 --accept-wording)")
        elif q.get("rev", 0) < old["rev"]:
            bad(ch, f"{qid}: rev가 줄었다")

    if js_pending:
        for (qid, choices, ans, _), res in zip(js_pending, run_predict_js([p[3] for p in js_pending]), strict=True):
            judge_predict(ch, qid, choices, ans, *res)

    for m in re.finditer(r'::quiz\{id="([^"]+)"\}', body):
        if m.group(1) not in ids:
            bad(ch, f"원고의 ::quiz{{id=\"{m.group(1)}\"}}에 해당하는 문항이 없다")

    inline = [q for q in items if q.get("placement") == "inline"]
    for sec, text in sections.items():
        title = text.splitlines()[0]
        n = sum(1 for q in inline if str(q.get("section")) == sec)
        if n > 2:
            bad(ch, f"{sec}절 절 중간 문항 {n}개(2개 이하)")
        if n == 0 and CODE_FENCE.search(text) and not any(w in title for w in NO_INLINE):
            bad(ch, f"{sec}절에 {LANG} 코드가 있는데 절 중간 문항이 없다")
    end = [q for q in items if q.get("placement") == "end"]
    if not 8 <= len(end) <= 12:
        bad(ch, f"장 끝 문항 {len(end)}개(8~12)")
    required_end_types = TYPES - {"predict"} if LANG == "bash" else TYPES
    for t in sorted(required_end_types - {q.get("type") for q in end}):
        bad(ch, f"장 끝에 {t} 문항이 없다")

    for i, o in enumerate(objectives, 1):
        if o.get("check") == "quiz" and i not in covered:
            bad(ch, f"목표 {i} '{o.get('text')}'에 연결된 문항이 없다")
        if o.get("check") == "notebook":
            if LANG != "python":
                bad(ch, f"목표 {i}: check: notebook은 python 과목(ai)만 쓴다. 이 과목은 check: exercise")
                continue
            nb = NOTEBOOKS / f"{path.stem}.ipynb"
            if not nb.exists() or "# 작성하세요" not in nb.read_text(encoding="utf-8"):
                bad(ch, f"목표 {i}: 실습 노트북 {nb.name}에 빈칸 셀이 없다")
        if o.get("check") == "exercise":
            if LANG == "python":
                bad(ch, f"목표 {i}: 이 과목은 check: notebook을 쓴다")
            else:
                check_exercise(ch, i, o)
    print(f"[{ch}] 문항 {len(items)}개(절 중간 {len(inline)}, 장 끝 {len(end)}), predict {sum(q.get('type') == 'predict' for q in items)}개 실행")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    accept = "--accept-wording" in sys.argv
    chapters = args or sorted(p.name[:4] for p in CONTENT.glob("ch*.md")
                              if p.read_text(encoding="utf-8").startswith("---"))
    lock = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    for ch in chapters:
        check(ch, lock, accept)
    if problems:
        print("\n".join(problems))
        print(f"\n실패 {len(problems)}건")
        sys.exit(1)
    LOCK.write_text(json.dumps(dict(sorted(lock.items())), ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("통과")


if __name__ == "__main__":
    main()
