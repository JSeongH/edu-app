# 19장 점검 스크립트. 앞단(front) 구역에서 shop-before와 shop-after에만 같은 점검을 하고 결과를 표로 보인다.
import http.client, socket, ssl
from urllib.parse import quote

PORTS = [22, 80, 443, 8080, 8443, 9000, 9443]
TARGETS = {"before": ("shop-before", 8080, False), "after": ("shop-after", 8443, True)}


def open_ports(host):
    found = []
    for port in PORTS:
        try:
            with socket.create_connection((host, port), timeout=1):
                found.append(port)
        except OSError:
            pass
    return found


def request(host, port, tls, method, path, body=None):
    if tls:  # 8장: 실험용 CA로 인증서와 이름을 검증한다
        ctx = ssl.create_default_context(cafile="/pki/ca.pem")
        conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=3)
    else:
        conn = http.client.HTTPConnection(host, port, timeout=3)
    headers = {"Content-Type": "application/x-www-form-urlencoded"} if body else {}
    conn.request(method, path, body=body, headers=headers)
    resp = conn.getresponse()
    text = resp.read().decode()
    conn.close()
    return resp.status, resp.getheader("Set-Cookie") or "", text


def audit(host, port, tls):
    r = {}
    r["A1 앞단에 열린 포트가 서비스 포트 하나뿐"] = open_ports(host) == [port]
    r["A2 전송 구간을 TLS로 암호화"] = tls and request(host, port, tls, "GET", "/search?q=pen")[0] == 200
    body = request(host, port, tls, "GET", "/search?q=" + quote("%' OR hidden=1 --"))[2]
    r["A3 SQL 삽입으로 숨긴 상품이 안 보임"] = "staff-salary" not in body
    body = request(host, port, tls, "GET", "/search?q=" + quote("<script>x</script>"))[2]
    r["A4 검색어를 출력 인코딩"] = "<script>" not in body
    cookie = request(host, port, tls, "POST", "/login", "user=alice&password=correct-horse")[1]
    r["A5 세션 쿠키에 HttpOnly·Secure·SameSite"] = all(a in cookie for a in ("HttpOnly", "Secure", "SameSite"))
    codes = [request(host, port, tls, "POST", "/login", "user=alice&password=wrong")[0] for _ in range(5)]
    r["A6 반복된 로그인 실패를 제한(429)"] = 429 in codes
    return r


results = {name: audit(*spec) for name, spec in TARGETS.items()}
for item in results["before"]:
    marks = ["통과" if results[n][item] else "실패" for n in TARGETS]
    print(f"{item}: before {marks[0]}, after {marks[1]}")
for name in TARGETS:
    print(f"{name}: {sum(results[name].values())}/{len(results[name])} 통과")
