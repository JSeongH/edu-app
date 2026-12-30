import os

pid = os.fork()
if pid == 0:
    os.execvp("echo", ["echo", "exec 뒤의 자식: 이제 echo 프로그램이다"])
    print("이 줄은 찍히지 않는다")
_, status = os.waitpid(pid, 0)
print("부모: echo의 종료 코드 =", os.waitstatus_to_exitcode(status))
