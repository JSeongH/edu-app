CELLS = [
    ("md", """# 10장 실습 · 포트 스캔과 노출 점검

10장에서 nmap으로 한 일을 표준 라이브러리로 작게 다시 만든다. 내 컴퓨터의 `127.0.0.1`에 빈 포트를 골라 듣는 소켓을 열고, 그 포트만 스캔한다. 실험망, Docker, 바깥 주소에는 아무것도 보내지 않는다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """import socket

def listen_any():
    srv = socket.create_server(('127.0.0.1', 0))   # 포트 0: 운영체제가 빈 포트를 고른다
    return srv, srv.getsockname()[1]

web, WEB_PORT = listen_any()
db, DB_PORT = listen_any()
gone, CLOSED_PORT = listen_any()
gone.close()                                     # 이 포트는 이제 아무도 듣지 않는다
print('준비 완료: 듣는 포트 2개, 닫은 포트 1개')"""),
    ("md", """## 1. 포트 하나 연결 스캔

`connect_scan(host, port)`는 그 포트에 TCP로 접속해 본다. 접속되면 `'open'`, 거절되면 `'closed'`, `timeout`초 안에 아무 답이 없으면 `'filtered'`를 반환한다.

<details><summary>힌트</summary>

`s.settimeout(timeout)` 뒤 `s.connect_ex((host, port))`는 성공하면 0을 돌려준다. 시간 초과는 `socket.timeout`(`TimeoutError`) 예외로 온다. 소켓은 `with`로 닫는다.

</details>"""),
    ("todo", """def connect_scan(host, port, timeout=1.0):
    with socket.socket() as s:
        s.settimeout(timeout)
        ...""", """def connect_scan(host, port, timeout=1.0):
    with socket.socket() as s:
        s.settimeout(timeout)
        try:
            code = s.connect_ex((host, port))
        except TimeoutError:
            return 'filtered'
        return 'open' if code == 0 else 'closed'"""),
    ("run", """assert connect_scan('127.0.0.1', WEB_PORT) == 'open'
assert connect_scan('127.0.0.1', CLOSED_PORT) == 'closed'
print('통과')"""),
    ("sol", """듣는 포트는 운영체제가 핸드셰이크를 끝내므로 앱이 `accept()`를 부르지 않아도 접속이 된다. 닫은 포트에서는 RST가 돌아와 `connect_ex`가 0이 아닌 오류 번호를 낸다. 오류 번호는 운영체제마다 다르므로(Linux와 Windows의 '연결 거부' 번호가 다르다) 0인지만 본다. `filtered`는 이 노트북에서는 나오지 않는다. 응답을 버리는 방화벽이 없기 때문이다."""),
    ("md", """## 2. 여러 포트 훑기

`scan_ports(host, ports)`는 포트마다 `connect_scan`을 불러 `{포트: 상태}` 사전을 반환한다. 사전은 포트 번호 순서로 만든다.

<details><summary>힌트</summary>

`for port in sorted(ports):`로 돌면서 결과를 사전에 넣는다.

</details>"""),
    ("todo", """def scan_ports(host, ports):
    return ...""", """def scan_ports(host, ports):
    return {port: connect_scan(host, port) for port in sorted(ports)}"""),
    ("run", """result = scan_ports('127.0.0.1', [DB_PORT, CLOSED_PORT, WEB_PORT])
assert result == {p: ('closed' if p == CLOSED_PORT else 'open') for p in sorted([DB_PORT, CLOSED_PORT, WEB_PORT])}
assert list(result) == sorted(result)
db.settimeout(1)
conn, addr = db.accept()                         # scan_ports가 DB_PORT에 접속한 흔적
conn.close()
print('통과: DB_PORT의 앱이 받은 연결의 출발지', addr[0])"""),
    ("sol", """점검 셀의 `db.accept()`는 DB_PORT의 앱이 연결을 실제로 받았는지 확인한다. `scan_ports`는 접속하자마자 끊었지만, 핸드셰이크는 운영체제가 이미 끝냈으므로 앱의 대기열에는 연결 하나가 남는다. 10-4절에서 본 것처럼 연결 스캔은 앱에게도 보인다."""),
    ("md", """## 3. 응답으로 상태 판정하기

10장 그림의 판정표를 함수로 만든다. `reply`는 `'syn-ack'`, `'rst'`, `'udp'`, ICMP는 `('icmp', 유형, 코드)`, 응답 없음은 `None`이다. ICMP 유형 3에서 코드 0, 1, 2, 3, 9, 10, 13은 filtered로 보되, UDP 스캔의 (3, 3)만 closed다. 표에 없는 ICMP는 `'?'`를 반환한다.

<details><summary>힌트</summary>

ICMP(튜플)를 먼저 처리하고, 그다음 TCP와 UDP를 사전으로 찾는다.

</details>"""),
    ("todo", """FILTER_CODES = {0, 1, 2, 3, 9, 10, 13}

def verdict(proto, reply):
    ...""", """FILTER_CODES = {0, 1, 2, 3, 9, 10, 13}

def verdict(proto, reply):
    if isinstance(reply, tuple):
        _, icmp_type, code = reply
        if proto == 'udp' and (icmp_type, code) == (3, 3):
            return 'closed'
        if icmp_type == 3 and code in FILTER_CODES:
            return 'filtered'
        return '?'
    if proto == 'tcp':
        return {'syn-ack': 'open', 'rst': 'closed', None: 'filtered'}[reply]
    return {'udp': 'open', None: 'open|filtered'}[reply]"""),
    ("run", """assert verdict('tcp', 'syn-ack') == 'open'
assert verdict('tcp', 'rst') == 'closed'
assert verdict('tcp', None) == 'filtered'
assert verdict('tcp', ('icmp', 3, 3)) == 'filtered'
assert verdict('udp', ('icmp', 3, 3)) == 'closed'
assert verdict('udp', ('icmp', 3, 10)) == 'filtered'
assert verdict('udp', 'udp') == 'open'
assert verdict('udp', None) == 'open|filtered'
assert verdict('tcp', ('icmp', 3, 4)) == '?'
print('통과')"""),
    ("sol", """같은 ICMP 포트 도달 불가(3, 3)가 TCP에서는 filtered, UDP에서는 closed다. TCP의 닫힌 포트는 원래 RST로 답하기 때문이다. 응답 없음도 TCP는 filtered, UDP는 open|filtered다. UDP 서비스는 모르는 요청에 답하지 않을 수 있기 때문이다."""),
    ("md", """## 4. nmap 출력 읽기

10장의 `nmap --reason` 출력에서 상태 줄만 골라 `{'포트/프로토콜': (상태, 이유)}` 사전을 만든다. 머리줄(`PORT`로 시작)과 빈 줄은 건너뛴다. 이유 칸의 `ttl 64`는 버린다.

<details><summary>힌트</summary>

`line.split()`의 0번이 포트, 1번이 상태, 3번이 이유다.

</details>"""),
    ("run", """BEFORE = '''PORT     STATE  SERVICE    REASON
22/tcp   closed ssh        reset ttl 64
80/tcp   open   http       syn-ack ttl 64
5432/tcp open   postgresql syn-ack ttl 64
6379/tcp closed redis      reset ttl 64
8080/tcp open   http-proxy syn-ack ttl 64
'''
AFTER = '''PORT     STATE    SERVICE    REASON
22/tcp   filtered ssh        no-response
80/tcp   open     http       syn-ack ttl 64
5432/tcp filtered postgresql no-response
6379/tcp filtered redis      no-response
8080/tcp closed   http-proxy reset ttl 64
'''
print('10-6절(방화벽 전)과 10-8절(방화벽 후)의 출력을 담았다')"""),
    ("todo", """def parse_nmap(text):
    table = {}
    ...
    return table""", """def parse_nmap(text):
    table = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith('PORT'):
            continue
        cols = line.split()
        table[cols[0]] = (cols[1], cols[3])
    return table"""),
    ("run", """b = parse_nmap(BEFORE)
assert b['80/tcp'] == ('open', 'syn-ack')
assert b['22/tcp'] == ('closed', 'reset')
assert len(b) == 5
assert parse_nmap(AFTER)['5432/tcp'] == ('filtered', 'no-response')
print('통과')"""),
    ("sol", """시작 시각이나 걸린 시간 줄은 실행마다 다르므로, 비교할 때는 상태 줄만 남긴다. 10장 원고에서 `grep -E '^PORT|/tcp'`로 거른 것과 같은 일이다."""),
    ("md", """## 5. 방화벽 전후 바뀐 포트

`changes(before, after)`는 두 사전(4번의 결과)을 비교해 상태가 바뀐 포트를 `(포트, 전 상태, 후 상태)` 목록으로 반환한다. 목록은 포트 문자열 순서로 정렬한다.

<details><summary>힌트</summary>

`for port in sorted(before):`로 돌면서 `before[port][0] != after[port][0]`인 것만 모은다.

</details>"""),
    ("todo", """def changes(before, after):
    ...""", """def changes(before, after):
    return [(p, before[p][0], after[p][0]) for p in sorted(before) if before[p][0] != after[p][0]]"""),
    ("run", """diff = changes(parse_nmap(BEFORE), parse_nmap(AFTER))
assert diff == [('22/tcp', 'closed', 'filtered'), ('5432/tcp', 'open', 'filtered'),
                ('6379/tcp', 'closed', 'filtered'), ('8080/tcp', 'open', 'closed')]
print('통과')"""),
    ("sol", """80번만 그대로다. 8080번은 앱이 여전히 듣는데도 `reject with tcp reset` 때문에 closed로 바뀌었고, 5432번은 앱이 듣는데도 filtered로 바뀌었다. 바깥 결과만 보면 두 앱이 사라진 것처럼 보인다. 그래서 다음 문제에서 서버 안의 목록과 맞춘다."""),
    ("md", """## 6. 노출 점검표 만들기

서버 안의 `ss` 결과 줄(`'tcp 0.0.0.0:5432'` 꼴)마다 할 일을 정한다. `needed_outside`에 든 것은 `'유지'`, 듣는 주소가 `127.0.0.1`이면 `'유지(자기 자신만)'`, `needed_local`에 든 것은 `'127.0.0.1로 좁힌다'`, 나머지는 `'서비스를 끈다'`다. 키는 `'tcp/5432'` 꼴이고, 결과는 `{키: 할 일}` 사전이다.

<details><summary>힌트</summary>

`proto, addr = line.split()`, `host, port = addr.rsplit(':', 1)`로 나눈다. 10-9절의 코드와 같은 순서로 조건을 본다.

</details>"""),
    ("run", """INSIDE = ['tcp 0.0.0.0:5432', 'tcp 0.0.0.0:80', 'tcp 0.0.0.0:8080', 'tcp 127.0.0.1:6379', 'udp 0.0.0.0:9999']
print(len(INSIDE), '줄')"""),
    ("todo", """def audit(inside, needed_outside, needed_local):
    plan = {}
    ...
    return plan""", """def audit(inside, needed_outside, needed_local):
    plan = {}
    for line in inside:
        proto, addr = line.split()
        host, port = addr.rsplit(':', 1)
        key = f'{proto}/{port}'
        if key in needed_outside:
            plan[key] = '유지'
        elif host == '127.0.0.1':
            plan[key] = '유지(자기 자신만)'
        elif key in needed_local:
            plan[key] = '127.0.0.1로 좁힌다'
        else:
            plan[key] = '서비스를 끈다'
    return plan"""),
    ("run", """plan = audit(INSIDE, {'tcp/80'}, {'tcp/5432'})
assert plan == {'tcp/5432': '127.0.0.1로 좁힌다', 'tcp/80': '유지', 'tcp/8080': '서비스를 끈다',
                'tcp/6379': '유지(자기 자신만)', 'udp/9999': '서비스를 끈다'}
assert audit(INSIDE, {'tcp/80', 'udp/9999'}, set())['udp/9999'] == '유지'
assert audit(INSIDE, {'tcp/80'}, set())['tcp/5432'] == '서비스를 끈다'
print('통과')"""),
    ("sol", """세 번째 점검처럼 데이터베이스를 같은 서버의 앱도 쓰지 않는다면 좁힐 것이 아니라 끈다. 끄는 것이 가장 확실하고, 그다음이 듣는 주소를 좁히는 것이며, 방화벽은 그 위에 겹치는 대책이다(5장의 순서)."""),
    ("run", """web.close()
db.close()
print('듣는 소켓을 닫았다')"""),
]
