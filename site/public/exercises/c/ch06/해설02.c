#include <stdio.h>

int main(void)
{
    char line[32];

    printf("Build\n");
    if (fgets(line, sizeof line, stdin) == NULL) {
        printf("입력을 읽지 못했습니다.\n");
        return 1;
    }
    printf("read=%s", line);
    return 0;
}
