"""외부 링크 검사(G5-2): 원고와 퀴즈의 http(s) 주소가 200이나 정상 리다이렉트로 응답하는지 본다. 배포 전 1회.

    python -I -X utf8 tools/check_links.py
    EDU_SUBJECT=js python -I -X utf8 tools/check_links.py   # 과목(기본 ai). content/<과목>이 없으면 멈춘다
"""
import ipaddress, os, re, sys, urllib.error, urllib.request
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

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


CONTENT = ROOT / "content" / subject()
URL = re.compile(r"https?://[^\s<>()\"'`\]]+")
HEADERS = {"User-Agent": "Mozilla/5.0 (edu-app link check)", "Accept": "text/html,*/*"}

def is_loopback(url):
    try:
        host = urlsplit(url).hostname
        return host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


urls = {}
files = [p for p in CONTENT.glob("ch*.md") if p.read_text(encoding="utf-8").startswith("---")]
for p in sorted(files) + sorted((CONTENT / "quiz").glob("ch*.yaml")):
    for u in URL.findall(p.read_text(encoding="utf-8")):
        url = u.rstrip(".,;:")
        if not is_loopback(url):
            urls.setdefault(url, set()).add(p.name[:4])


def fetch(url):
    # HEAD를 받지 않는 사이트가 있어 실패하면 GET으로 다시 본다(리다이렉트는 urllib이 따라간다)
    last = None
    for method in ("HEAD", "GET"):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method=method, headers=HEADERS), timeout=20) as r:
                return r.status, None
        except urllib.error.HTTPError as e:
            last = (e.code, None)
        except Exception as e:
            last = (None, type(e).__name__)
    return last


with ThreadPoolExecutor(8) as ex:
    results = dict(zip(urls, ex.map(fetch, urls)))
fails = 0
for url, (status, err) in sorted(results.items()):
    if status != 200:
        fails += 1
        print(f"[실패] {status or err} {url} ({', '.join(sorted(urls[url]))})")
print(f"외부 링크 {len(urls)}개, 실패 {fails}건")
sys.exit(1 if fails else 0)
