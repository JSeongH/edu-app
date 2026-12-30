import os

pid = os.fork()
if pid == 0:
    os._exit(0)
os.waitid(os.P_PID, pid, os.WEXITED | os.WNOWAIT)
with open(f"/proc/{pid}/status") as f:
    state = next(line for line in f if line.startswith("State:"))
print("wait 전:", state.split(maxsplit=1)[1].strip())
os.waitpid(pid, 0)
print("wait 뒤에 /proc에 남아 있나:", os.path.exists(f"/proc/{pid}"))
