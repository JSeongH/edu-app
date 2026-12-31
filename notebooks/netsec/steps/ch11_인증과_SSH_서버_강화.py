CELLS = [
    ("md", """# 11장 실습 · 인증과 SSH 서버 강화

11장에서 한 일을 표준 라이브러리로 다시 만든다. 앞부분은 비밀번호를 솔트와 scrypt로 저장하고 검증하는 함수, 뒷부분은 sshd 로그에서 실패한 로그인을 출발지별로 세는 함수와 `sshd -T` 출력을 점검하는 함수다. 로그와 설정은 11장 실험의 출력을 글자로 담아 쓴다. 실험망, Docker, 바깥 주소에는 아무것도 보내지 않는다. 빈칸(`...`)을 채우고 바로 아래 점검 셀을 실행한다. 마지막에 커널을 재시작해 처음부터 모두 실행한다."""),
    ("run", """import hashlib, hmac, os, re

# 실습 속도를 위해 n을 2**14로 작게 둔다. 실제 서비스는 11-4절처럼 2**17 이상을 쓴다.
N_LOG2, R, P = 14, 8, 1
MAXMEM = 2**28

def scrypt(password, salt, n_log2, r, p, dklen=32):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**n_log2, r=r, p=p, maxmem=MAXMEM, dklen=dklen)

print('준비 완료: 시험용 scrypt 길이', len(scrypt('x', bytes(16), N_LOG2, R, P)))"""),
    ("md", """## 1. 저장할 한 줄 만들기

`hash_password(password, salt=None, n_log2=N_LOG2)`는 11-4절처럼 `scrypt$n_log2$r$p$솔트16진수$결과16진수` 꼴의 문자열을 반환한다. `salt`가 `None`이면 `os.urandom(16)`으로 새로 만든다. 결과 길이는 32바이트다. 위의 `scrypt` 함수를 쓴다.

<details><summary>힌트</summary>

`salt.hex()`와 `dk.hex()`로 바이트를 16진수 글자로 바꾸고, f-문자열로 `$`를 사이에 넣는다. `r`과 `p`는 위의 `R`, `P`를 쓴다.

</details>"""),
    ("todo", """def hash_password(password, salt=None, n_log2=N_LOG2):
    ...""", """def hash_password(password, salt=None, n_log2=N_LOG2):
    if salt is None:
        salt = os.urandom(16)
    dk = scrypt(password, salt, n_log2, R, P)
    return f'scrypt${n_log2}${R}${P}${salt.hex()}${dk.hex()}'"""),
    ("run", """fixed = hash_password('sunny-day-42', salt=bytes(16))
assert isinstance(fixed, str)
parts = fixed.split('$')
assert parts[:4] == ['scrypt', '14', '8', '1']
assert parts[4] == '00' * 16 and len(parts[5]) == 64
assert parts[5] == scrypt('sunny-day-42', bytes(16), 14, 8, 1).hex()
a, b = hash_password('sunny-day-42'), hash_password('sunny-day-42')
assert a != b, '솔트가 무작위이면 같은 비밀번호도 줄이 달라야 한다'
print('통과')"""),
    ("sol", """솔트를 고정하면 결과가 매번 같아 점검할 수 있다. 솔트를 주지 않으면 `os.urandom(16)`이 매번 다른 값을 내므로 같은 비밀번호도 저장 줄이 달라진다. 11-3절에서 솔트 없는 SHA-256 표에 kim과 lee의 비밀번호가 같다는 것이 드러났던 문제가 이것으로 사라진다. 비밀번호 자체는 줄 어디에도 없다."""),
    ("md", """## 2. 검증하기

`verify_password(password, record)`는 저장한 줄에서 매개변수와 솔트를 꺼내 입력한 비밀번호로 다시 계산하고, 저장한 결과와 `hmac.compare_digest`로 비교해 `True`나 `False`를 반환한다. 매개변수는 전역 값이 아니라 **줄에 적힌 값**을 써야 한다.

<details><summary>힌트</summary>

`alg, n_log2, r, p, salt_hex, dk_hex = record.split('$')` 뒤 `int(...)`와 `bytes.fromhex(...)`로 바꾼다. 결과 길이는 `len(dk_hex) // 2`다.

</details>"""),
    ("todo", """def verify_password(password, record):
    ...""", """def verify_password(password, record):
    alg, n_log2, r, p, salt_hex, dk_hex = record.split('$')
    dk = scrypt(password, bytes.fromhex(salt_hex), int(n_log2), int(r), int(p), dklen=len(dk_hex) // 2)
    return hmac.compare_digest(dk, bytes.fromhex(dk_hex))"""),
    ("run", """rec = hash_password('sunny-day-42')
assert verify_password('sunny-day-42', rec) is True
assert verify_password('sunny-day-43', rec) is False
old = hash_password('blue-river-7', n_log2=12)          # 옛 계수로 저장한 줄
assert verify_password('blue-river-7', old) is True, '줄에 적힌 n을 써야 한다'
print('통과')"""),
    ("sol", """점검의 마지막 줄은 계수 12로 저장한 옛 줄이다. 전역 `N_LOG2`(14)로 계산하면 다른 값이 나와 맞는 비밀번호도 거절된다. 그래서 저장 줄에 작업 계수를 함께 적는다. 비교에 `==` 대신 `hmac.compare_digest`를 쓴 까닭은 6장에서 본 대로 비교 시간으로 몇 바이트까지 맞았는지 새지 않게 하려는 것이다."""),
    ("md", """## 3. 계수를 올려야 하는 줄 찾기

`needs_rehash(record, min_log2)`는 줄에 적힌 `n_log2`가 `min_log2`보다 작으면 `True`를 반환한다. 11-4절에서 OWASP 지침은 계수를 올릴 때 사용자가 다음에 로그인할 때 다시 해시하는 방법을 가장 흔하다고 했다."""),
    ("todo", """def needs_rehash(record, min_log2):
    ...""", """def needs_rehash(record, min_log2):
    return int(record.split('$')[1]) < min_log2"""),
    ("run", """assert needs_rehash(hash_password('x', n_log2=12), 14) is True
assert needs_rehash(hash_password('x', n_log2=14), 14) is False
assert needs_rehash(hash_password('x'), 17) is True      # 이 노트북의 14는 실제 권장(17)보다 작다
print('통과')"""),
    ("sol", """세 번째 점검이 보여 주듯 이 노트북의 계수는 실습용이라 실제 권장값보다 작다. 실제 서비스라면 이런 줄은 다음 로그인 때 바꿔야 한다."""),
    ("md", """## 4. 로그인하면서 계수 올리기

`login(users, name, password, min_log2)`는 사전 `users`(`{이름: 저장 줄}`)에서 줄을 찾아 검증한다. 없는 사용자이거나 틀리면 `False`를 반환하고 아무것도 바꾸지 않는다. 맞으면 `True`를 반환하고, 그 줄이 `needs_rehash`이면 **그 자리에서** `hash_password(password, n_log2=min_log2)`로 다시 저장한다. 비밀번호 원문을 아는 순간은 로그인할 때뿐이다."""),
    ("todo", """def login(users, name, password, min_log2):
    ...""", """def login(users, name, password, min_log2):
    record = users.get(name)
    if record is None or not verify_password(password, record):
        return False
    if needs_rehash(record, min_log2):
        users[name] = hash_password(password, n_log2=min_log2)
    return True"""),
    ("run", """users = {'kim': hash_password('sunny-day-42', n_log2=12)}
before = users['kim']
assert login(users, 'kim', 'wrong', 14) is False and users['kim'] == before
assert login(users, 'nobody', 'x', 14) is False
assert login(users, 'kim', 'sunny-day-42', 14) is True
assert users['kim'].split('$')[1] == '14', '맞게 로그인하면 새 계수로 다시 저장해야 한다'
assert login(users, 'kim', 'sunny-day-42', 14) is True
print('통과')"""),
    ("sol", """틀린 비밀번호로는 줄을 바꾸지 않는다. 바꾸려면 새 줄을 만들 비밀번호 원문이 있어야 하는데, 틀린 값으로 다시 저장하면 진짜 사용자가 들어오지 못한다. 없는 사용자도 `False`로 똑같이 돌려준다. 11-7절에서 클라이언트가 계정 유무와 관계없이 같은 답을 받았던 것과 같은 생각이다."""),
    ("md", """## 5. 실패 줄에서 계정과 출발지 꺼내기

아래 `LOG`는 11-8절의 lab 출력이다. `parse_failure(line)`은 `Failed password` 줄이면 `(계정, IP)` 튜플을, 아니면 `None`을 반환한다. 없는 계정의 줄(`for invalid user admin from …`)에서는 `admin`을 계정으로 꺼낸다.

<details><summary>힌트</summary>

11-8절의 정규식 `^Failed password for (?:invalid user )?(\\S+) from (\\S+) port `를 쓰고 `m.groups()`를 반환한다.

</details>"""),
    ("run", """LOG = '''Failed password for lab from 10.77.11.3 port N ssh2
Accepted password for lab from 10.77.11.3 port N ssh2
Failed password for root from 10.77.11.4 port N ssh2
Invalid user admin from 10.77.11.4 port N
Failed password for invalid user admin from 10.77.11.4 port N ssh2
Invalid user test from 10.77.11.4 port N
Failed password for invalid user test from 10.77.11.4 port N ssh2
Failed password for lab from 10.77.11.4 port N ssh2'''.splitlines()
print(len(LOG), '줄')"""),
    ("todo", """def parse_failure(line):
    ...""", """FAILED = re.compile(r'^Failed password for (?:invalid user )?(\\S+) from (\\S+) port ')

def parse_failure(line):
    m = FAILED.match(line)
    return m.groups() if m else None"""),
    ("run", """assert parse_failure(LOG[0]) == ('lab', '10.77.11.3')
assert parse_failure(LOG[1]) is None
assert parse_failure(LOG[3]) is None
assert parse_failure(LOG[4]) == ('admin', '10.77.11.4')
assert sum(parse_failure(l) is not None for l in LOG) == 5
print('통과')"""),
    ("sol", """`Accepted`와 `Invalid user` 줄은 실패 줄이 아니므로 `None`이다. `(?:invalid user )?`를 빼면 `admin`과 `test`의 실패 줄이 맞지 않아 실패가 5개가 아니라 3개로 세어진다."""),
    ("md", """## 6. 출발지별로 세고 반복 실패 고르기

`suspicious(lines, threshold)`는 실패 줄을 출발지 IP별로 세어 `threshold`번 이상 실패한 IP를 정렬한 목록으로 반환한다. 5번의 `parse_failure`를 쓴다."""),
    ("todo", """def suspicious(lines, threshold):
    ...""", """def suspicious(lines, threshold):
    counts = {}
    for line in lines:
        got = parse_failure(line)
        if got:
            counts[got[1]] = counts.get(got[1], 0) + 1
    return sorted(ip for ip, n in counts.items() if n >= threshold)"""),
    ("run", """assert suspicious(LOG, 3) == ['10.77.11.4']
assert suspicious(LOG, 1) == ['10.77.11.3', '10.77.11.4']
assert suspicious(LOG, 5) == []
by_user = {}
for l in LOG:
    got = parse_failure(l)
    if got:
        by_user[got[0]] = by_user.get(got[0], 0) + 1
assert max(by_user.values()) == 2      # 계정별로는 lab의 2번이 가장 많다
print('통과: 계정별로 세면 3번을 넘는 계정이 없다', by_user)"""),
    ("sol", """`intruder`(`10.77.11.4`)는 계정 넷에 한 번씩 시도했다. 계정별로 세면 가장 많은 `lab`도 2번(서로 다른 두 출발지)이라 기준 3번에 걸리지 않는다. 출발지별로 세야 여러 계정을 한 번씩 건드리는 패스워드 스프레이 모양이 보인다. 기준 3번이 오타 몇 번 낸 정상 사용자까지 잡는지는 17장에서 오탐으로 따진다."""),
    ("md", """## 7. `sshd -T` 출력 점검

`audit(text, want)`는 `sshd -T` 출력(한 줄에 `키워드 값`)을 사전으로 읽어, `want`의 키워드마다 값이 다르거나 없으면 `(키워드, 실제 값 또는 None, 원하는 값)`을 모아 키워드 순서로 정렬한 목록을 반환한다. 아래 `BEFORE`와 `AFTER`는 11-6절과 11-10절의 출력이다."""),
    ("run", """BEFORE = '''maxauthtries 6
permitrootlogin without-password
pubkeyauthentication yes
passwordauthentication yes
kbdinteractiveauthentication no
strictmodes yes'''
AFTER = '''maxauthtries 3
permitrootlogin no
pubkeyauthentication yes
passwordauthentication no
kbdinteractiveauthentication no
strictmodes yes
allowusers lab'''
WANT = {'passwordauthentication': 'no', 'permitrootlogin': 'no', 'pubkeyauthentication': 'yes',
        'kbdinteractiveauthentication': 'no', 'allowusers': 'lab'}
print('강화 전후의 sshd -T 출력을 담았다')"""),
    ("todo", """def audit(text, want):
    ...""", """def audit(text, want):
    conf = dict(line.split(' ', 1) for line in text.splitlines() if line.strip())
    return sorted((k, conf.get(k), v) for k, v in want.items() if conf.get(k) != v)"""),
    ("run", """assert audit(BEFORE, WANT) == [('allowusers', None, 'lab'),
                               ('passwordauthentication', 'yes', 'no'),
                               ('permitrootlogin', 'without-password', 'no')]
assert audit(AFTER, WANT) == []
print('통과')"""),
    ("sol", """강화 전에는 비밀번호 로그인이 켜져 있고, root는 키로 들어올 수 있으며(`without-password`), `AllowUsers`가 없다. 강화 뒤에는 원하는 값과 다른 줄이 없다. 설정 파일이 아니라 `sshd -T`가 보여 주는 실제 값으로 점검하는 까닭은, 같은 키워드가 앞에서 먼저 정해지면 파일에 적은 값이 쓰이지 않기 때문이다(11-10절)."""),
]
