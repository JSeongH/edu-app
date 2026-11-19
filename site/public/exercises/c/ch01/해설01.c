#include <stdio.h>

int main(void)
{
    int count = 4;
    printf("before=%d\n", count);

    count = count + 2;

    printf("after=%d\n", count);
    return 0;
}
