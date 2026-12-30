# netsec ch08 퀴즈 판정 (격리 풀이 뒤)

입력: ch08 항목 9개. 수정 파일: `content/netsec/quiz/ch08.yaml`(rev 1 유지, id 그대로). 원고는 고치지 않았다.

실행 확인: (1) 이 환경의 OpenSSL 3.0.13으로 자체 서명 인증서의 `openssl s_server`(127.0.0.1)를 띄워 s_client 기본 동작을 봤다. (2) 원고 8-3절의 compose.yaml·default.conf·mkcert.sh를 주소만 10.99.8.0/28로 바꿔 임시 프로젝트 `qfns08`로 띄웠다. 끝나고 `down -v`로 지웠고 볼륨이 남지 않은 것을 확인했다.

| ID | 지적 | 판정 | 근거 | 고친 내용 |
|---|---|---|---|---|
| ch08-i01 | 메모: 실행 결과 확인 | 기각 | check_quiz predict 일치 | 없음 |
| ch08-i09 | 원고 문장을 베낀 너무 쉬운 OX | 수용 | 원고 문장을 그대로 옮긴 OX였다 | `-v` 없이 down만 하면 키가 남는지 판단하는 OX로 바꿈(정답 거짓). 근거: 8-9절 문장, Docker 문서 docker compose down의 `-v, --volumes`(이름 붙은 볼륨 삭제) |
| ch08-e01 | 원고 문장을 베낀 너무 쉬운 문항 | 수용 | 발문이 표의 무결성 칸을 그대로 옮겨 낱말만으로 풀렸다 | 암호문 레코드 한 바이트를 뒤집은 상황에서 지켜진 성질을 고르게 함(정답 무결성). 6-5·6-6절과 이어 생각하게 함. 정답 위치 2→1 |
| ch08-e03 | 원고 문장을 베낀 너무 쉬운 문항 | 수용 | 정답 보기가 원고 문장 그대로였다 | 옵션 없이 CA도 주지 않은 s_client가 어떻게 되는지 예측하게 함(정답: 오류를 보여 주지만 연결된다). 실행 확인: 기본은 `verify error:num=18:self-signed certificate` 뒤 `CONNECTION ESTABLISHED`, `-verify_return_error`를 붙이면 `certificate verify failed`로 멈춤. 정답 위치 1 유지 |
| ch08-e04 | 원고 문장을 베낀 너무 쉬운 문항, 해설이 보기 위치로 말함(표시) | 수용 | 코드와 출력이 원고 8-5절과 글자 그대로 같았다. 해설에 '마지막 보기'가 있었다 | `create_default_context()`와 `SSLContext(PROTOCOL_TLS_CLIENT)`의 check_hostname을 비교하는 새 코드로 바꿈(출력 `True True CERT_REQUIRED`, Python 3.12 실행 확인). 해설을 보기 내용으로 씀. 정답 위치 0→1 |
| ch08-e05 | 원고 문장을 베낀 너무 쉬운 OX | 수용 | 원고 문장을 그대로 옮긴 OX였다 | `--resolve`를 붙여도 이름 검사는 그대로인지 판단하는 OX로 바꿈(정답 참). 근거를 같은 절 "curl은 주소창의 이름 `www.lab.test`를 SAN과 비교했다."로 바꿈 |
| ch08-e06 | 메모: -k도 연결은 성공하나 원고가 쓰지 말라 해 '가장 알맞은'으로 하나 | 기각 | 메모에 동의. 원고 8-7절 근거 문장으로 하나로 정해진다 | 없음 |
| ch08-e07 | 원고 문장을 베낀 너무 쉬운 문항 | 수용 | 정답 보기가 원고 문장 그대로였다 | 같은 끼어들기에서 `-k` 대신 `--cacert`를 쓰는 클라이언트는 어떻게 되는지 묻는 문항으로 바꿈(정답: 검증 실패로 비밀번호를 보내지 않는다). 정답 위치 2→0 |
| ch08-e10 | 메모: 오류 번호 회상형 | 수용 | 오류 번호를 외워 적는 회상형이었다 | `--resolve lab.test:443:…`로 `https://lab.test/`에 접속한 curl 종료 코드(0)를 SAN 내용으로 추론하는 빈칸으로 바꿈. 임시 실험: `hello over https`, rc=0(같은 실험에서 `api.lab.test`는 `curl: (60) … 'api.lab.test'`). 근거를 같은 절 "세 경우 모두 curl 종료 코드 60…"으로 바꿈 |

정답 위치(mcq·predict 13문항): {0:4, 1:1, 2:5, 3:3} → {0:4, 1:3, 2:3, 3:3}.

check_quiz: 형식·분량·근거·predict 통과. 남은 메시지는 quiz.lock.json 해시 불일치 7건(무시).
