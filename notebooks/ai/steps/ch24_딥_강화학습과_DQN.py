"""24장 CartPole DQN 실습 문제와 해설."""

CELLS = [
    ("md", """# 24장 · 막대 균형 잡기

00장 환경에 Gymnasium 1.2.2가 필요하다. 화면 렌더링과 GPU는 쓰지 않는다.
권장 시간 150분. 1~6번은 작은 텐서로 먼저 확인하고 7~10번은 앞의 함수를 재사용한다.
마지막 실험은 총 54,000번 행동하므로 시간이 걸린다. 해설과 비교한 뒤 커널을 재시작해 전체 실행한다."""),
    ("run", """import copy
import random
from statistics import mean
import gymnasium as gym
import numpy as np
import torch
from torch import nn

torch.set_num_threads(1)"""),
    ("md", """## 1. 행동 가치 신경망

입력 4, 은닉층 두 개(각 64, ReLU), 출력 2인 완전연결망을 반환한다.

<details><summary>힌트</summary>

nn.Sequential로 층을 계산 순서대로 연결한다.

</details>"""),
    ("todo", """def network():
    raise NotImplementedError()""", """def network():
    return nn.Sequential(nn.Linear(4, 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 2))"""),
    ("run", """probe = network()
assert probe(torch.zeros(3,4)).shape == (3,2)
assert sum(p.numel() for p in probe.parameters()) == 4610
assert isinstance(probe[-1],nn.Linear)
print("통과")"""),
    ("sol", """4×64+64, 64×64+64, 64×2+2를 더하면 4,610개다. 출력은 실수 두 개다."""),
    ("md", """## 2. 탐욕 행동

관측 하나에서 가장 큰 Q의 행동 번호를 파이썬 정수로 반환한다.

<details><summary>힌트</summary>

no_grad 안에서 argmax의 결과를 item으로 꺼낸다.

</details>"""),
    ("todo", """def greedy(net, obs):
    raise NotImplementedError()""", """def greedy(net, obs):
    with torch.no_grad():
        return net(torch.as_tensor(obs, dtype=torch.float32)).argmax().item()"""),
    ("run", """assert greedy(lambda x: torch.tensor([-3.,-1.]), np.zeros(4)) == 1
assert greedy(lambda x: torch.tensor([2.,2.]), np.zeros(4)) == 0
print("통과")"""),
    ("sol", """Q가 둘 다 음수여도 더 큰 쪽을 선택한다. 동점이면 첫 인덱스를 쓴다."""),
    ("md", """## 3. 탐험 일정

0번째 행동에서 1로 시작해 4000번째에 0.05가 되도록 선형으로 줄이고 이후 유지한다.

<details><summary>힌트</summary>

기울기는 −0.95/4000이다.

</details>"""),
    ("todo", """def epsilon(t):
    raise NotImplementedError()""", """def epsilon(t):
    return max(0.05, 1 - 0.95 * t / 4000)"""),
    ("run", """assert epsilon(0)==1 and abs(epsilon(2000)-0.525)<1e-6
assert abs(epsilon(4000)-0.05)<1e-6 and epsilon(6000)==0.05
print("통과")"""),
    ("sol", """행동 번호를 기준으로 줄인다. 에피소드 길이가 달라져도 같은 행동 예산에서 탐험 일정이 유지된다."""),
    ("md", """## 4. 재생 배치

size가 32 이상이다. replay이면 rng.sample로 전체에서 중복 없이 32개를, 아니면 마지막 32개를 순서대로 뽑는다.

<details><summary>힌트</summary>

저장된 인덱스는 0부터 size−1까지다.

</details>"""),
    ("todo", """def indices(size, replay, rng):
    raise NotImplementedError()""", """def indices(size, replay, rng):
    if replay:
        return rng.sample(range(size), 32)
    return range(size - 32, size)"""),
    ("run", """assert list(indices(60,False,random.Random(1)))==list(range(28,60))
assert list(indices(60,True,random.Random(1)))==random.Random(1).sample(range(60),32)
assert list(indices(32,False,random.Random(2)))==list(range(32))
assert list(indices(100,True,random.Random(7)))==random.Random(7).sample(range(100),32)
print("통과")"""),
    ("sol", """두 조건의 배치 크기를 맞춘다. 최근 배치도 이웃한 갱신에서 일부 경험을 다시 사용한다."""),
    ("md", """## 5. 실행한 행동만 선택

values는 (B,2), acts는 (B,)이다. 선택한 값만 (B,)로 반환한다.

<details><summary>힌트</summary>

gather에서 인덱스 차원을 맞추고 열 축만 없앤다.

</details>"""),
    ("todo", """def selected(values, acts):
    raise NotImplementedError()""", """def selected(values, acts):
    return values.gather(1, acts[:, None]).squeeze(1)"""),
    ("run", """assert torch.equal(selected(torch.tensor([[1.,3.],[4.,2.]]),torch.tensor([1,0])),torch.tensor([3.,4.]))
assert selected(torch.ones(1,2),torch.tensor([0])).shape==(1,)
assert torch.equal(selected(torch.tensor([[3.,1.],[5.,2.],[-1.,-4.]]),torch.tensor([1,1,0])),torch.tensor([1.,2.,-1.]))
print("통과")"""),
    ("sol", """차원을 지정하지 않고 squeeze하면 배치 한 개에서 배치 축도 사라질 수 있다."""),
    ("md", """## 6. 종료 마스크

할인율 0.99로 목표를 만든다. done은 실제 종료를 뜻하는 불리언 벡터다.

<details><summary>힌트</summary>

다음 Q에서 행별 최댓값을 읽는다.

</details>"""),
    ("todo", """def targets(r, done, next_q):
    raise NotImplementedError()""", """def targets(r, done, next_q):
    return r + 0.99 * (~done).float() * next_q.max(dim=1).values"""),
    ("run", """y = targets(torch.ones(2),torch.tensor([True,False]),torch.tensor([[1.,9.],[3.,1.]]))
assert torch.allclose(y,torch.tensor([1.,3.97]))
y = targets(torch.tensor([2.,-1.]),torch.tensor([False,True]),torch.tensor([[-5.,-2.],[3.,9.]]))
assert y.shape == (2,) and torch.allclose(y,torch.tensor([.02,-1.]),atol=1e-6)
print("통과")"""),
    ("sol", """실제 종료만 미래 항을 지운다. 시간 제한은 다음 상태의 가치를 포함한다."""),
    ("md", """## 7. 한 번의 최적화

batch의 각 항목은 (현재 관측, 행동 정수, 보상 실수, 다음 관측, 실제 종료)다. Smooth L1 손실과 기울기 노름 제한 10을 사용해 온라인 모델만 갱신한다.

<details><summary>힌트</summary>

zip(*batch)로 분리한 뒤 관측은 np.stack과 torch.from_numpy로 묶는다. 목표는 no_grad에서 만든다.

</details>"""),
    ("todo", """def update(net, target, opt, batch):
    raise NotImplementedError()""", """def update(net, target, opt, batch):
    s, a, r, nxt, done = zip(*batch)
    pred = selected(net(torch.from_numpy(np.stack(s))), torch.tensor(a))
    with torch.no_grad():
        y = targets(torch.tensor(r), torch.tensor(done, dtype=torch.bool),
                    target(torch.from_numpy(np.stack(nxt))))
    loss = nn.functional.smooth_l1_loss(pred, y)
    opt.zero_grad()
    loss.backward()
    nn.utils.clip_grad_norm_(net.parameters(), 10.0)
    opt.step()"""),
    ("run", """torch.manual_seed(42)
online = network()
fixed = copy.deepcopy(online)
before = [p.detach().clone() for p in online.parameters()]
obs = np.zeros(4,dtype=np.float32)
update(online,fixed,torch.optim.Adam(online.parameters(),lr=0.001),[(obs,0,1.,obs,False)]*32)
assert any(not torch.equal(a,b) for a,b in zip(before,online.parameters()))
assert all(torch.equal(a,b) and b.grad is None for a,b in zip(before,fixed.parameters()))
print("통과")"""),
    ("sol", """선택한 현재 Q에만 직접 손실을 걸고 목표 계산에서는 기울기를 추적하지 않는다."""),
    ("md", """## 8. 훈련과 동기화

본문의 조건대로 train을 완성한다. 매개변수 replay와 frozen은 각각 무작위 재생과 별도 타깃 사용 여부다.

<details><summary>힌트</summary>

먼저 종료와 시간 제한을 구분하고, 다음으로 갱신 횟수를 기준으로 100회마다 복사한다.

</details>"""),
    ("todo", """def train(seed, replay=True, frozen=True, steps=6000):
    torch.manual_seed(seed)
    act_rng, batch_rng = random.Random(seed), random.Random(seed + 1000)
    net = network()
    target = copy.deepcopy(net) if frozen else net
    opt = torch.optim.Adam(net.parameters(), lr=0.001)
    env = gym.make("CartPole-v1")
    memory = []
    obs, _ = env.reset(seed=seed)
    updates = 0
    for t in range(steps):
        a = act_rng.randrange(2) if act_rng.random() < epsilon(t) else greedy(net, obs)
        nxt, reward, ended, limit, _ = env.step(a)
        raise NotImplementedError()  # 전이를 저장한다
        if len(memory) > 5000:
            memory.pop(0)
        if len(memory) >= 256 and t % 2 == 1:
            ids = indices(len(memory), replay, batch_rng)
            update(net, target, opt, [memory[i] for i in ids])
            updates += 1
            if frozen and updates % 100 == 0:
                raise NotImplementedError()  # 타깃을 동기화한다
        raise NotImplementedError()  # 다음 관측을 정한다
    env.close()
    return net""", """def train(seed, replay=True, frozen=True, steps=6000):
    torch.manual_seed(seed)
    act_rng, batch_rng = random.Random(seed), random.Random(seed + 1000)
    net = network()
    target = copy.deepcopy(net) if frozen else net
    opt = torch.optim.Adam(net.parameters(), lr=0.001)
    env = gym.make("CartPole-v1")
    memory = []
    obs, _ = env.reset(seed=seed)
    updates = 0
    for t in range(steps):
        a = act_rng.randrange(2) if act_rng.random() < epsilon(t) else greedy(net, obs)
        nxt, reward, ended, limit, _ = env.step(a)
        memory.append((obs, a, reward, nxt, ended))
        if len(memory) > 5000:
            memory.pop(0)
        if len(memory) >= 256 and t % 2 == 1:
            ids = indices(len(memory), replay, batch_rng)
            update(net, target, opt, [memory[i] for i in ids])
            updates += 1
            if frozen and updates % 100 == 0:
                target.load_state_dict(net.state_dict())
        obs = env.reset()[0] if ended or limit else nxt
    env.close()
    return net"""),
    ("run", """short = train(0,steps=460)
assert short(torch.zeros(2,4)).shape==(2,2)
assert all(torch.isfinite(p).all() for p in short.parameters())
torch.manual_seed(0)
assert any(not torch.equal(a,b) for a,b in zip(short.parameters(),network().parameters()))
print("통과")"""),
    ("sol", """256번째 행동부터 두 행동마다 갱신한다. 초기 모델을 다시 만들어 실제로 가중치가 변했는지 확인한다."""),
    ("md", """## 9. 고정 평가

시드 10000~10009에서 탐험과 갱신 없이 한 에피소드씩 평가해 평균을 반환한다.

<details><summary>힌트</summary>

실제 종료나 시간 제한 중 하나라도 참이면 해당 시행을 끝낸다.

</details>"""),
    ("todo", """def evaluate(net):
    raise NotImplementedError()""", """def evaluate(net):
    env = gym.make("CartPole-v1")
    scores = []
    for seed in range(10000, 10010):
        obs, _ = env.reset(seed=seed)
        total = 0
        while True:
            obs, r, ended, limit, _ = env.step(greedy(net, obs))
            total += r
            if ended or limit:
                break
        scores.append(total)
    env.close()
    return mean(scores)"""),
    ("run", """saved = [p.detach().clone() for p in short.parameters()]
score = evaluate(short)
assert 1 <= score <= 500 and score == evaluate(short)
assert all(torch.equal(a,b) for a,b in zip(saved,short.parameters()))
print("통과")"""),
    ("sol", """평가 열 번은 한 모델의 시작 상태를 바꾸는 실험이다. 모델 열 개를 학습한 것과 다르다."""),
    ("md", """## 10. 세 조건 비교

본문과 같은 세 조건을 같은 순서로 비교한다. 조건마다 훈련 시드 0~2 순으로 train을 호출하고 각 모델을 evaluate로 평가한다. 한 줄에 replay, frozen, 세 점수의 파이썬 목록, 소수 첫째 자리로 반올림한 평균을 공백으로 구분해 출력한다. 아래 점검 셀이 비교를 실행한다.

<details><summary>힌트</summary>

replay와 frozen 중 한 번에 하나만 False로 바꾼다.

</details>"""),
    ("todo", """def compare():
    raise NotImplementedError()""", """def compare():
    for replay, frozen in [(True, True), (False, True), (True, False)]:
        scores = [evaluate(train(s, replay, frozen)) for s in range(3)]
        print(replay, frozen, scores, round(mean(scores), 1))"""),
    ("run", """import io
from contextlib import redirect_stdout
from inspect import signature
from types import FunctionType
from ast import literal_eval
train_args = signature(train)
train_calls, scores_seen = [], []
original_train, original_eval = train, evaluate
def checked_train(*args, **kwargs):
    bound = train_args.bind(*args, **kwargs)
    bound.apply_defaults()
    train_calls.append(tuple(bound.arguments.values()))
    return original_train(*args, **kwargs)
def checked_eval(net):
    score = original_eval(net)
    scores_seen.append(score)
    return score
log = io.StringIO()
checked_compare = FunctionType(compare.__code__, dict(compare.__globals__, train=checked_train, evaluate=checked_eval))
with redirect_stdout(log):
    checked_compare()
print(log.getvalue())
conditions = [(True,True),(False,True),(True,False)]
assert train_calls == [(s,r,f,6000) for r,f in conditions for s in range(3)]
assert len(scores_seen) == 9
for i, (line, flags) in enumerate(zip(log.getvalue().splitlines(),conditions,strict=True)):
    r, f, rest = line.split(maxsplit=2)
    values, avg = rest.rsplit(maxsplit=1)
    actual = scores_seen[3*i:3*i+3]
    assert [r,f] == list(map(str,flags))
    assert literal_eval(values) == actual and float(avg) == round(mean(actual),1)
print("통과")"""),
    ("sol", """결과를 표에 옮기고 시드별 순위가 일치하는지 확인한다. 점수 자체는 장비와 버전에 따라 달라져 고정 정답으로 채점하지 않는다."""),
    ("md", """## 실험 보고서

세 조건의 훈련 행동 수, 갱신 수, 시드별 점수와 범위를 적는다. 같은 시드에서 기본 조건과 각 변형의 차이를 구한다.
무작위 재생을 끄면 표본의 시간 순서와 경험의 나이가 함께 달라진다. 이 비교만으로 확정할 수 없는 결론을 하나 적는다."""),
]
