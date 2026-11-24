#include <stdio.h>

void set_if_present(int *target, int value)
{
    if (target != NULL) {
        *target = value;
    }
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
