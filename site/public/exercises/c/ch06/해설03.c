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
    name[strcspn(name, "\n")] = '\0';
    printf("name=[%s]\n", name);
    return 0;
}
