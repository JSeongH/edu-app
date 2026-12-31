import os

x = 10
pid = os.fork()
if pid == 0:
    x += 1
    print(f"자식: fork가 돌려준 값 0, x = {x}", flush=True)
    os._exit(3)
_, status = os.waitpid(pid, 0)
print(f"부모: 자식이 끝났다, x = {x}")
print(f"부모: 자식의 종료 코드 = {os.waitstatus_to_exitcode(status)}")
