#include <stdio.h>

void set_if_present(int *target, int value)
{
    /* TODO */
    /* target이 NULL이 아닐 때만 가리키는 값을 설정한다. */
}

int main(void)
{
    int value = 10;

    set_if_present(&value, 30);
    set_if_present(NULL, 50);
    printf("Build\n");
    printf("value=%d\n", value);
    printf("empty=1\n");
    return 0;
}
