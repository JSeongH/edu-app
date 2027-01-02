CELLS = [
    ("md", """# 15장 실습 · 서비스로 나누는 비용, 2단계 커밋, 사가, 명령 쪽 복제본

빈칸 셀의 `...`를 채우고 바로 아래 점검 셀을 실행한다. 모든 문제는 책방 서비스의 ordering, inventory, payment, catalog를 쓴다. 실제 서버나 데이터베이스는 띄우지 않고 Python 자료 구조로 만든 모형을 쓴다. 표준 라이브러리만 쓴다."""),
    ("run", """import math

MONTH = 30 * 24 * 60                      # 30일을 분으로
print('준비 완료')"""),
    ("md", """## 1. 배치마다 주문 흐름의 네트워크 호출 수와 허용 중단

`flow_cost(layout, flow, a=0.999)`를 만든다. `layout`은 맥락 → 배포 단위 이름 딕셔너리이고, `flow`는 주문 한 건이 닿는 맥락 목록이다. 주문 흐름이 거치는 배포 단위 수를 `k`라 하면 네트워크 호출 수는 `k - 1`, 가용성은 `a ** k`(장애가 서로 독립이라는 가정)다. `(호출 수, 30일 허용 중단 분을 소수 첫째 자리로 반올림한 값)`을 돌려준다.

<details><summary>힌트</summary>

`flow`에 있는 맥락만 보고 `{layout[m] for m in flow}`로 배포 단위를 모은다. 허용 중단은 `MONTH * (1 - 가용성)`이다.

</details>"""),
    ("todo", """def flow_cost(layout, flow, a=0.999):
    return ...""", """def flow_cost(layout, flow, a=0.999):
    units = {layout[m] for m in flow}
    availability = a ** len(units)
    return len(units) - 1, round(MONTH * (1 - availability), 1)"""),
    ("run", """FLOW = ["ordering", "cart", "catalog", "inventory", "payment"]
mono = {m: "웹 앱" for m in FLOW + ["notification"]}
assert flow_cost(mono, FLOW) == (0, 43.2)
assert flow_cost({**mono, "catalog": "catalog 서비스"}, FLOW) == (1, 86.4)
assert flow_cost({**mono, "notification": "알림 서비스"}, FLOW) == (0, 43.2)   # 흐름 밖은 그대로
assert flow_cost({m: m for m in FLOW}, FLOW) == (4, 215.6)
assert flow_cost({m: m for m in FLOW}, FLOW, a=0.9999) == (4, 21.6)
print('통과')"""),
    ("sol", """흐름 밖의 notification을 떼는 것은 주문 API의 허용 중단을 바꾸지 않는다. 흐름 안의 모듈을 하나 뗄 때마다 곱에 항이 하나 늘어난다. 서비스마다 99.99%로 올리면 같은 다섯 단위도 21.6분에 그친다. 나눌지는 "무엇을 떼나"와 "뗀 것을 얼마나 튼튼하게 만드나"를 함께 본다(15-2절)."""),
    ("md", """## 2. 변경 기록으로 함께 배포 비율 세기

`co_deploy_ratio(changes, service_of)`를 만든다. `changes`는 변경마다 `{맥락: {고친 계층, ...}}` 딕셔너리의 목록이다. `service_of(context, layer)`는 그 코드가 들어 있는 서비스 이름을 돌려주는 함수다. 변경 하나가 고친 (맥락, 계층) 칸들의 서비스가 둘 이상이면 함께 배포한 변경이다. 함께 배포한 변경의 비율을 돌려준다.

<details><summary>힌트</summary>

변경마다 `{service_of(c, layer) for c, layers in change.items() for layer in layers}`의 크기를 본다.

</details>"""),
    ("todo", """def co_deploy_ratio(changes, service_of):
    return ...""", """def co_deploy_ratio(changes, service_of):
    together = 0
    for change in changes:
        services = {service_of(c, layer) for c, layers in change.items() for layer in layers}
        together += len(services) >= 2
    return together / len(changes)"""),
    ("run", """CHANGES = [
    {"catalog": {"표현", "응용"}}, {"catalog": {"응용", "인프라"}}, {"cart": {"표현", "도메인"}},
    {"payment": {"도메인", "인프라"}, "ordering": {"표현"}}, {"notification": {"응용"}},
    {"ordering": {"표현", "도메인", "인프라"}}, {"inventory": {"도메인", "인프라"}},
    {"ordering": {"표현", "인프라"}},
]
assert co_deploy_ratio(CHANGES, lambda c, layer: c) == 0.125
assert co_deploy_ratio(CHANGES, lambda c, layer: layer) == 0.875
assert co_deploy_ratio(CHANGES, lambda c, layer: "웹 앱") == 0.0
assert co_deploy_ratio(CHANGES, lambda c, layer: "주문 서비스" if c in ("ordering", "payment") else c) == 0.0
print('통과')"""),
    ("sol", """모놀리스는 배포 단위가 하나라 비율이 늘 0이다. 그 대신 어떤 변경이든 전체를 내보낸다. 마지막 점검은 ordering과 payment를 한 서비스로 묶으면 "새 결제 수단"이 한 서비스 안에서 끝나는 것을 보인다. 함께 바뀌는 것을 한 서비스에 두는 것이 분산 모놀리스를 피하는 길이다(15-3절)."""),
    ("md", """## 3. 2단계 커밋 참여자의 상태와 잠금

`run_2pc(votes, coordinator_dies)`를 만든다. `votes`는 참여자 이름 → 찬성 여부(`True`/`False`) 딕셔너리다. 1단계에서 찬성한 참여자는 `("준비됨", True)`(상태, 잠금), 반대한 참여자는 `("되돌림", False)`가 된다. `coordinator_dies`가 참이면 거기서 멈춘다. 아니면 2단계에서 모두 찬성했을 때 준비된 참여자를 `("커밋", False)`로, 하나라도 반대했으면 `("되돌림", False)`로 바꾼다. 참여자 이름 → (상태, 잠금) 딕셔너리를 돌려준다.

<details><summary>힌트</summary>

먼저 1단계 결과로 딕셔너리를 만들고, 지휘자가 살아 있을 때만 `all(votes.values())`로 결정해 "준비됨"인 참여자만 바꾼다.

</details>"""),
    ("todo", """def run_2pc(votes, coordinator_dies=False):
    return ...""", """def run_2pc(votes, coordinator_dies=False):
    states = {name: ("준비됨", True) if yes else ("되돌림", False) for name, yes in votes.items()}
    if coordinator_dies:
        return states
    final = "커밋" if all(votes.values()) else "되돌림"
    return {name: (final, False) if s == "준비됨" else (s, lock) for name, (s, lock) in states.items()}"""),
    ("run", """V = {"ordering": True, "inventory": True, "payment": True}
assert run_2pc(V) == {n: ("커밋", False) for n in V}
assert run_2pc({**V, "payment": False}) == {n: ("되돌림", False) for n in V}
assert run_2pc(V, coordinator_dies=True) == {n: ("준비됨", True) for n in V}
died = run_2pc({**V, "inventory": False}, coordinator_dies=True)
assert died == {"ordering": ("준비됨", True), "inventory": ("되돌림", False), "payment": ("준비됨", True)}
print('통과')"""),
    ("sol", """지휘자가 죽은 마지막 경우, 반대한 inventory는 결과를 알기에 혼자 되돌렸다. 찬성한 ordering과 payment는 결과가 "되돌림"이어야 하는데도 그것을 모른 채 잠금을 쥐고 있다. 2단계 커밋의 약점은 준비된 참여자가 혼자 끝낼 수 없다는 데 있다(15-5절)."""),
    ("md", """## 4. 보상을 거꾸로 실행하는 오케스트레이션 사가

`run_saga(steps, world)`를 만든다. `steps`는 `(이름, 할 일, 보상)` 튜플 목록이고, 할 일과 보상은 `world`를 받는 함수다(보상이 없으면 `None`). 할 일을 차례로 부르다가 `RuntimeError`가 나면, 그때까지 **끝난** 단계의 보상을 거꾸로 부르고 `("실패", 실패한 단계 이름)`을 돌려준다. 모두 끝나면 `("완료", None)`을 돌려준다. 실패한 단계 자신의 보상은 부르지 않는다.

<details><summary>힌트</summary>

끝난 단계의 보상을 리스트에 쌓고, 실패하면 `reversed`로 부른다. `None`인 보상은 쌓지 않는다.

</details>"""),
    ("todo", """def run_saga(steps, world):
    return ...""", """def run_saga(steps, world):
    done = []
    for name, action, compensate in steps:
        try:
            action(world)
        except RuntimeError:
            for undo in reversed(done):
                undo(world)
            return "실패", name
        if compensate:
            done.append(compensate)
    return "완료", None"""),
    ("run", """def make_steps(fail_at=None):
    def act(name):
        def f(w):
            if name == fail_at:
                raise RuntimeError(name)
            w["log"].append(name)
        return f
    def undo(name):
        return lambda w: w["log"].append("보상:" + name)
    return [("접수", act("접수"), undo("접수")), ("예약", act("예약"), undo("예약")),
            ("결제", act("결제"), undo("결제")), ("확정", act("확정"), None)]

w = {"log": []}
assert run_saga(make_steps(), w) == ("완료", None) and w["log"] == ["접수", "예약", "결제", "확정"]
w = {"log": []}
assert run_saga(make_steps("결제"), w) == ("실패", "결제")
assert w["log"] == ["접수", "예약", "보상:예약", "보상:접수"]
w = {"log": []}
assert run_saga(make_steps("접수"), w) == ("실패", "접수") and w["log"] == []
w = {"log": []}
assert run_saga(make_steps("확정"), w)[0] == "실패" and w["log"][-3:] == ["보상:결제", "보상:예약", "보상:접수"]
print('통과')"""),
    ("sol", """첫 단계가 실패하면 보상할 것이 없다. 결제가 실패하면 결제 자신은 보상하지 않고 예약과 접수만 거꾸로 되돌린다. 확정이 실패하면 승인된 결제까지 되돌려야 해서 환불이 나간다. 그래서 확정은 실패할 일이 거의 없는 자기 저장소 쓰기로 두고, 되돌릴 수 없는 일은 확정 뒤로 민다(15-6절)."""),
    ("md", """## 5. 실패 지점별 최종 상태 표

문제 4의 `run_saga`로 책방 주문 사가를 돌려, 실패 지점마다 끝 상태를 모은 표를 만든다. `outcome_table(order)`는 실패 지점 `[None, "재고 예약", "결제", "확정"]` 각각에 대해 새 세계(`{"status": None, "stock": 3, "charged": 0}`)에서 사가를 돌리고, `{실패 지점: (주문 상태, 재고, 청구 금액)}`을 돌려준다. 단계는 주문 접수(`status`를 `"대기"`로, 보상은 `"취소됨"`으로), 재고 예약(`stock`에서 `order["qty"]`를 빼기, 보상은 더하기), 결제(`charged`에 `order["amount"]`를 더하기, 보상은 빼기), 확정(`status`를 `"확정"`으로, 보상 없음)이다. 실패 지점의 단계는 할 일 대신 `RuntimeError`를 낸다.

<details><summary>힌트</summary>

실패 지점을 받아 단계 목록을 만드는 안쪽 함수를 두고, 할 일마다 `if name == fail_at: raise RuntimeError(name)`을 먼저 넣는다. `dict.update`는 `None`을 돌려주므로 `lambda w: w.update(status="대기")`처럼 쓸 수 있다.

</details>"""),
    ("todo", """def outcome_table(order):
    return ...""", """def outcome_table(order):
    def steps(fail_at):
        def guard(name, f):
            def g(w):
                if name == fail_at:
                    raise RuntimeError(name)
                f(w)
            return g
        return [
            ("주문 접수", guard("주문 접수", lambda w: w.update(status="대기")), lambda w: w.update(status="취소됨")),
            ("재고 예약", guard("재고 예약", lambda w: w.update(stock=w["stock"] - order["qty"])),
             lambda w: w.update(stock=w["stock"] + order["qty"])),
            ("결제", guard("결제", lambda w: w.update(charged=w["charged"] + order["amount"])),
             lambda w: w.update(charged=w["charged"] - order["amount"])),
            ("확정", guard("확정", lambda w: w.update(status="확정")), None),
        ]
    table = {}
    for fail_at in [None, "재고 예약", "결제", "확정"]:
        w = {"status": None, "stock": 3, "charged": 0}
        run_saga(steps(fail_at), w)
        table[fail_at] = (w["status"], w["stock"], w["charged"])
    return table"""),
    ("run", """t = outcome_table({"qty": 2, "amount": 36000})
assert t[None] == ("확정", 1, 36000)
assert t["재고 예약"] == ("취소됨", 3, 0)
assert t["결제"] == ("취소됨", 3, 0)
assert t["확정"] == ("취소됨", 3, 0)
for k, v in t.items():
    print(k, v)
print('통과')"""),
    ("sol", """어느 지점에서 실패하든 끝 상태는 "확정, 재고 줄고 청구됨" 아니면 "취소됨, 재고 그대로, 청구 0" 둘 가운데 하나다. 사가는 중간 상태를 거치지만, 끝에서는 맥락마다 따로 커밋한 변경들이 서로 맞는다. 표에 보이지 않는 것은 중간에 남이 본 상태(15-7절)와, 확정 실패 때 승인과 환불이 손님 카드에 남는다는 점이다."""),
    ("md", """## 6. 버전으로 오래된 이벤트를 버리는 명령 쪽 복제본

ordering이 catalog의 가격 복제본을 갖는다. `apply_events(replica, events)`를 만든다. `replica`는 책 → `(버전, 가격)` 딕셔너리이고, `events`는 `(책, 버전, 가격)` 목록이다. 이벤트의 버전이 복제본에 있는 버전보다 클 때만 반영한다. 복제본에 없는 책은 버전 0으로 본다. 원래 딕셔너리를 고치지 않고 새 딕셔너리를 돌려준다.

<details><summary>힌트</summary>

`new = dict(replica)`로 복사한 뒤 `new.get(book, (0, None))[0]`과 비교한다.

</details>"""),
    ("todo", """def apply_events(replica, events):
    return ...""", """def apply_events(replica, events):
    new = dict(replica)
    for book, version, price in events:
        if version > new.get(book, (0, None))[0]:
            new[book] = (version, price)
    return new"""),
    ("run", """R = {"b1": (1, 18000)}
assert apply_events(R, [("b1", 3, 19000), ("b1", 2, 20000)]) == {"b1": (3, 19000)}
assert apply_events(R, [("b1", 2, 20000), ("b1", 2, 20000)]) == {"b1": (2, 20000)}
assert apply_events(R, [("b2", 1, 24000)]) == {"b1": (1, 18000), "b2": (1, 24000)}
assert apply_events(R, []) == R and R == {"b1": (1, 18000)}
print('통과')"""),
    ("sol", """버전 비교 하나로 늦게 온 이벤트와 두 번 온 이벤트를 함께 걸렀다. 같은 버전이 다시 오면 반영하지 않으므로 이 갱신은 멱등이다. 그래도 이벤트가 오기 전까지 복제본은 옛 가격을 쓴다. 그 불일치 창을 얼마까지 받아들일지는 코드가 아니라 업무 규칙으로 정한다(15-8절)."""),
]
