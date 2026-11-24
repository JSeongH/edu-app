#include <stdio.h>
#include <string.h>

int main(void)
{
    char name[32];

    printf("Build\n");
    if (fgets(name, sizeof name, stdin) == NULL) {
        printf("입력을 읽지 못했습니다.\n");
        return 1;
    }
    /* TODO */
    /* 읽은 줄의 개행을 찾아 널 문자로 바꾼다. */
    printf("name=[%s]\n", name);
    return 0;
}
