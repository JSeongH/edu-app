"""그림 생성 결과 비교: python -I -X utf8 tools/compare_figures.py [기준 커밋, 기본 HEAD]

기준 커밋의 figures/ai/와 지금 작업 트리의 figures/ai/를 임시 폴더에 각각 복사해 그림을 만들고,
SVG의 생성 시각(<dc:date>)을 지우고 id를 나타난 순서대로 다시 붙인 뒤 내용을 비교한다.
실제 site/public/figures/ai/에는 쓰지 않는다. 같으면 종료 코드 0, 다르면 1.
"""
import difflib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = "figures/ai"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def copy_from_commit(commit, dest):
    # 기준 커밋의 figures/ai/ 파일(하위 폴더 제외)을 그대로 꺼낸다
    names = git("ls-tree", "--name-only", commit, f"{FIG_DIR}/").decode("utf-8").split()
    for name in names:
        (dest / Path(name).name).write_bytes(git("show", f"{commit}:{name}"))


def copy_from_worktree(dest):
    for p in (ROOT / FIG_DIR).glob("*.py"):
        shutil.copy2(p, dest / p.name)


def build(tmp, label, fill):
    # tmp/label/figures/ai/figures.py → parents[2]/site/public/figures/ai 에 그림이 생긴다
    base = tmp / label
    src = base / "figures" / "ai"
    out = base / "site" / "public" / "figures" / "ai"
    src.mkdir(parents=True)
    out.mkdir(parents=True)
    fill(src)
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(src / "figures.py")],
                       cwd=base, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        print(f"[{label}] 그림 생성 실패\n{r.stdout}{r.stderr}")
        sys.exit(1)
    return {p.name: p for p in out.iterdir() if p.is_file()}


def normalize(text):
    text = re.sub(r"<dc:date>.*?</dc:date>", "", text, flags=re.S)
    ids = {}
    for old in re.findall(r'\bid="([^"]+)"', text):
        ids.setdefault(old, f"id{len(ids)}")
    pat = re.compile(r'(\bid="|#)([^"\s)#]+)')
    return pat.sub(lambda m: m.group(1) + ids.get(m.group(2), m.group(2)), text)


def main():
    commit = sys.argv[1] if len(sys.argv) > 1 else "HEAD"
    tmp = Path(tempfile.mkdtemp(prefix="compare_figures_"))
    try:
        old = build(tmp, "old", lambda d: copy_from_commit(commit, d))
        new = build(tmp, "new", copy_from_worktree)
        bad = 0
        for name in sorted(set(old) - set(new)):
            print(f"사라짐: {name}"); bad += 1
        for name in sorted(set(new) - set(old)):
            print(f"새로 생김: {name}"); bad += 1
        for name in sorted(set(old) & set(new)):
            if name.endswith(".svg"):
                a = normalize(old[name].read_text(encoding="utf-8"))
                b = normalize(new[name].read_text(encoding="utf-8"))
            else:
                a, b = old[name].read_bytes(), new[name].read_bytes()
            if a != b:
                bad += 1
                print(f"다름: {name}")
                if isinstance(a, str):
                    diff = difflib.unified_diff(a.splitlines(), b.splitlines(), commit, "작업 트리", lineterm="", n=1)
                    for line in list(diff)[:20]:
                        print("  " + line)
        if bad:
            print(f"차이 {bad}건 (기준 {commit}, 그림 {len(old)}개 / {len(new)}개)")
            return 1
        print(f"그림 {len(old)}개 동일 (기준 {commit})")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
