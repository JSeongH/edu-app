CELLS = [
    ("md", """# 8장 실습 · Python ssl로 TLS 연결 열기

이 노트북은 내 컴퓨터의 `127.0.0.1`에 작은 TLS 서버를 띄우고 `ssl` 모듈로 접속한다. 첫 셀이 `openssl` 명령으로 임시 폴더에 7장과 같은 루트 CA → 중간 CA → 서버 인증서를 만든다. 키는 임시 폴더에만 있고 커널을 끝내면 지워진다. 저장소나 다른 폴더로 옮기지 않는다.

`openssl` 명령이 없으면 첫 셀이 실패한다. Linux와 WSL Ubuntu에는 보통 설치되어 있다. Windows의 Git Bash에 든 openssl로 되는지는 확인하지 못했다(미검증)."""),
    ("run", """import atexit, shutil, socket, ssl, subprocess, tempfile, threading
from pathlib import Path

PKI = Path(tempfile.mkdtemp(prefix="ch08_pki_"))
atexit.register(shutil.rmtree, PKI, ignore_errors=True)

def sh(*args):
    subprocess.run(args, cwd=PKI, check=True, capture_output=True)

def newkey(name):
    sh("openssl", "genpkey", "-algorithm", "EC", "-pkeyopt", "ec_paramgen_curve:P-256", "-out", name)

newkey("root.key")
sh("openssl", "req", "-x509", "-new", "-key", "root.key", "-subj", "/CN=NetSec Lab Root CA", "-days", "3650",
   "-set_serial", "1", "-addext", "basicConstraints=critical,CA:TRUE",
   "-addext", "keyUsage=critical,keyCertSign,cRLSign", "-out", "root.crt")
newkey("inter.key")
sh("openssl", "req", "-new", "-key", "inter.key", "-subj", "/CN=NetSec Lab Intermediate CA", "-out", "inter.csr")
(PKI / "inter.ext").write_text("basicConstraints=critical,CA:TRUE,pathlen:0\\nkeyUsage=critical,keyCertSign,cRLSign\\n")
sh("openssl", "x509", "-req", "-in", "inter.csr", "-CA", "root.crt", "-CAkey", "root.key", "-set_serial", "2",
   "-days", "1825", "-extfile", "inter.ext", "-out", "inter.crt")
newkey("server.key")
sh("openssl", "req", "-new", "-key", "server.key", "-subj", "/CN=www.lab.test", "-out", "server.csr")
(PKI / "server.ext").write_text("basicConstraints=critical,CA:FALSE\\nkeyUsage=critical,digitalSignature\\n"
                                "extendedKeyUsage=serverAuth\\nsubjectAltName=DNS:www.lab.test,DNS:lab.test\\n")
sh("openssl", "x509", "-req", "-in", "server.csr", "-CA", "inter.crt", "-CAkey", "inter.key", "-set_serial", "3",
   "-days", "30", "-extfile", "server.ext", "-out", "server.crt")
(PKI / "server-chain.crt").write_bytes((PKI / "server.crt").read_bytes() + (PKI / "inter.crt").read_bytes())

def start_server():
    \"\"\"127.0.0.1의 빈 포트에 TLS 서버를 띄우고 포트 번호를 돌려준다. 연결마다 한 줄을 답한다.\"\"\"
    sctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    sctx.load_cert_chain(PKI / "server-chain.crt", PKI / "server.key")
    lsock = socket.create_server(("127.0.0.1", 0))
    def serve():
        while True:
            conn, _ = lsock.accept()
            try:
                with sctx.wrap_socket(conn, server_side=True) as tls:
                    tls.recv(1024)
                    tls.sendall(b"hello over https\\n")
            except (ssl.SSLError, OSError):
                pass
    threading.Thread(target=serve, daemon=True).start()
    return lsock.getsockname()[1]

PORT = start_server()
print("인증서와 서버 준비 완료")"""),
    ("md", """## 1. 실험용 루트만 믿는 클라이언트 컨텍스트

`client_context(cafile)`는 `ssl.create_default_context(cafile=...)`로 만든 컨텍스트를 돌려준다. 이렇게 하면 시스템 신뢰 저장소 대신 주어진 CA 파일을 믿는다. 8-7절의 `--cacert`와 같은 일이다.

<details><summary>힌트</summary>

`ssl.create_default_context(cafile=str(cafile))` 한 줄이다.

</details>"""),
    ("todo", """def client_context(cafile):
    return ...""", """def client_context(cafile):
    return ssl.create_default_context(cafile=str(cafile))"""),
    ("run", """ctx = client_context(PKI / "root.crt")
assert isinstance(ctx, ssl.SSLContext)
assert ctx.verify_mode == ssl.CERT_REQUIRED and ctx.check_hostname
print("통과")"""),
    ("sol", """`create_default_context`는 서버 인증용일 때 `CERT_REQUIRED`와 이름 검사를 켠다(8-5절). `cafile`을 주면 그 파일의 CA만 신뢰 앵커로 쓴다."""),
    ("md", """## 2. TLS로 접속해 연결 정보 읽기

`fetch(ctx, host)`는 `127.0.0.1:PORT`에 TCP로 접속하고, `ctx.wrap_socket(..., server_hostname=host)`로 TLS를 연다. `b"GET / HTTP/1.1\\r\\n\\r\\n"`을 보낸 뒤 받은 응답을 읽고 `(버전, 암호 모음 이름, 응답)` 튜플을 돌려준다. 버전은 `tls.version()`, 암호 모음은 `tls.cipher()[0]`이다.

<details><summary>힌트</summary>

`with socket.create_connection(("127.0.0.1", PORT)) as raw:` 안에서 `with ctx.wrap_socket(raw, server_hostname=host) as tls:`를 연다. `server_hostname`은 SNI와 이름 검사에 함께 쓰인다.

</details>"""),
    ("todo", """def fetch(ctx, host):
    return ...""", """def fetch(ctx, host):
    with socket.create_connection(("127.0.0.1", PORT)) as raw:
        with ctx.wrap_socket(raw, server_hostname=host) as tls:
            tls.sendall(b"GET / HTTP/1.1\\r\\n\\r\\n")
            return tls.version(), tls.cipher()[0], tls.recv(1024)"""),
    ("run", """version, cipher, body = fetch(client_context(PKI / "root.crt"), "www.lab.test")
assert version == "TLSv1.3", version
assert cipher.startswith("TLS_") and ("GCM" in cipher or "CHACHA20" in cipher), cipher
assert body == b"hello over https\\n"
print("통과:", version, cipher)"""),
    ("sol", """s_client와 curl에서 본 것처럼 TLS 1.3과 인증 암호(AES-GCM 또는 ChaCha20-Poly1305)가 협상된다. 어느 암호 모음이 골라지는지는 Python이 링크한 OpenSSL에 따라 다를 수 있어 점검은 이름의 꼴만 본다."""),
    ("md", """## 3. 검증 실패 원인 꺼내기

`failure(ctx, host)`는 `fetch`를 불러 보고, `ssl.SSLCertVerificationError`가 나면 그 예외의 `verify_message`를 돌려준다. 성공하면 `"OK"`를 돌려준다.

<details><summary>힌트</summary>

`try: fetch(...)` / `except ssl.SSLCertVerificationError as e: return e.verify_message`.

</details>"""),
    ("todo", """def failure(ctx, host):
    return ...""", """def failure(ctx, host):
    try:
        fetch(ctx, host)
    except ssl.SSLCertVerificationError as e:
        return e.verify_message
    return "OK\""""),
    ("run", """good = client_context(PKI / "root.crt")
assert failure(good, "www.lab.test") == "OK"
assert "Hostname mismatch" in failure(good, "evil.lab.test")
assert "unable to get local issuer certificate" in failure(client_context(PKI / "inter.crt"), "www.lab.test") or \\
       "unable to get issuer certificate" in failure(client_context(PKI / "inter.crt"), "www.lab.test")
print("통과")"""),
    ("sol", """이름이 SAN에 없으면 이름 불일치, 믿는 CA로 체인이 끝나지 않으면 발급자를 찾지 못했다는 메시지가 나온다(8-6절, 7장의 오류 62와 20). 중간 CA만 믿게 하면 그 위의 루트를 찾지 못해 실패한다."""),
    ("md", """## 4. 검증을 끈 컨텍스트가 받아들이는 것

`insecure_context()`는 이름 검사와 인증서 검증을 모두 끈 클라이언트 컨텍스트를 돌려준다(`curl -k`와 같다). 그다음 점검 셀은 **아무 CA도 주지 않았는데** 접속이 성공하는 것을 확인한다. 이런 컨텍스트를 실제 코드에 쓰지 않는다.

<details><summary>힌트</summary>

`ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)`를 만들고 `check_hostname = False`를 **먼저** 둔 뒤 `verify_mode = ssl.CERT_NONE`으로 둔다. 순서가 바뀌면 오류가 난다.

</details>"""),
    ("todo", """def insecure_context():
    return ...""", """def insecure_context():
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname = False
    c.verify_mode = ssl.CERT_NONE
    return c"""),
    ("run", """bad = insecure_context()
assert bad.verify_mode == ssl.CERT_NONE and not bad.check_hostname
assert fetch(bad, "evil.lab.test")[2] == b"hello over https\\n"
print("통과: 검증을 끄면 엉뚱한 이름도 통과한다")"""),
    ("sol", """연결은 여전히 TLS 1.3으로 암호화되지만, 반대편이 누구인지 확인하지 않는다(8-7절). 중간에 선 공격자의 자체 서명 인증서도 받아들이게 된다. 사설 CA를 쓸 때는 1번처럼 그 CA만 믿게 한다."""),
    ("md", """## 5. 관찰자가 평문으로 보는 메시지

`visible(messages)`는 `(보낸 쪽, 이름)` 목록에서 ServerHello까지(포함)의 메시지 이름만 목록으로 돌려준다. ServerHello가 없으면 모두 평문이다.

<details><summary>힌트</summary>

반복하면서 이름을 먼저 넣고, 그 이름이 `"ServerHello"`이면 멈춘다.

</details>"""),
    ("todo", """def visible(messages):
    return ...""", """def visible(messages):
    out = []
    for _, name in messages:
        out.append(name)
        if name == "ServerHello":
            break
    return out"""),
    ("run", """flight = [("C", "ClientHello"), ("S", "ServerHello"), ("S", "EncryptedExtensions"), ("S", "Certificate"),
          ("S", "CertificateVerify"), ("S", "Finished"), ("C", "Finished")]
assert visible(flight) == ["ClientHello", "ServerHello"]
assert visible([("C", "GET /"), ("S", "200 OK")]) == ["GET /", "200 OK"]
print("통과")"""),
    ("sol", """RFC 9846은 ServerHello 뒤의 모든 핸드셰이크 메시지를 암호화한다. 둘째 점검처럼 TLS가 없는 평문 HTTP는 모든 메시지가 보인다."""),
    ("md", """## 6. 오류 문구를 7장의 번호로

curl이나 s_client의 오류 한 줄을 받아 7장의 openssl 오류 번호(20, 62, 10)로 돌려준다. 해당하지 않으면 None. 판정 낱말: `local issuer` → 20, `subject name matches` 또는 `hostname mismatch`(대소문자 무시) → 62, `has expired` → 10.

<details><summary>힌트</summary>

`line.lower()`로 바꾼 뒤 낱말이 들어 있는지 차례로 본다.

</details>"""),
    ("todo", """def error_code(line):
    return ...""", """def error_code(line):
    s = line.lower()
    if "local issuer" in s:
        return 20
    if "subject name matches" in s or "hostname mismatch" in s:
        return 62
    if "has expired" in s:
        return 10
    return None"""),
    ("run", """assert error_code("curl: (60) SSL certificate problem: unable to get local issuer certificate") == 20
assert error_code("curl: (60) SSL: no alternative certificate subject name matches target host name 'evil.lab.test'") == 62
assert error_code("verify error:num=10:certificate has expired") == 10
assert error_code(failure(client_context(PKI / "root.crt"), "evil.lab.test")) == 62
assert error_code("hello over https") is None
print("통과")"""),
    ("sol", """도구마다 문구는 달라도 원인은 같은 셋이다. 믿지 않는 루트(20), 이름 불일치(62), 만료(10). 고칠 곳은 연결을 받아들이게 하는 옵션이 아니라 인증서나 신뢰 설정이다(8-6절)."""),
]
