#include <stdio.h>

int main(void)
{
    int value = 10;
    int *p = &value;

    *p = *p + 5;
    printf("Build\n");
    printf("value=%d\n", value);
    return 0;
}
