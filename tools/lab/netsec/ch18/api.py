# 18장 실험용 내부 API. 상호 TLS로 호출한 서비스를 확인하고, 허용 목록의 서비스에만 답한다.
import json, ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALLOWED = {"web"}  # 이 API를 부를 수 있는 서비스(클라이언트 인증서의 CN)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        cert = self.connection.getpeercert()
        caller = dict(rdn[0] for rdn in cert["subject"])["commonName"]
        if caller in ALLOWED:
            code, body = 200, f"주문 3건 (호출한 서비스: {caller})\n"
        else:
            code, body = 403, f"거부: 허용 목록에 없는 서비스({caller})\n"
        print(json.dumps({"src": self.client_address[0], "caller": caller, "status": code}), flush=True)
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("/pki/api.pem", "/pki/api.key")
ctx.load_verify_locations("/pki/ca.pem")
ctx.verify_mode = ssl.CERT_REQUIRED  # 클라이언트 인증서가 없거나 CA가 서명하지 않았으면 거절


class TLSServer(ThreadingHTTPServer):
    # TLS 핸드셰이크를 연결마다의 스레드에서 한다. 듣는 소켓을 통째로 감싸면 핸드셰이크가
    # accept() 안에서 일어나, 말 없는 연결 하나가 다른 모든 연결을 막는다.
    def finish_request(self, request, client_address):
        request.settimeout(5)  # 읽기·쓰기 한 번마다 5초까지 기다린다. 5초 동안 아무것도 오지 않으면 끊는다
        try:
            tls = ctx.wrap_socket(request, server_side=True)
        except OSError:  # 인증서가 없거나, 핸드셰이크 중 5초 동안 아무것도 오지 않은 연결
            return
        try:
            super().finish_request(tls, client_address)
        finally:
            self.shutdown_request(tls)  # 쓰기 쪽부터 닫아, 읽지 않은 요청이 남아도 응답이 먼저 간다


TLSServer(("0.0.0.0", 8443), Handler).serve_forever()
