import os

print("fork 전에 찍은 줄")
pid = os.fork()
if pid > 0:
    os.waitpid(pid, 0)
