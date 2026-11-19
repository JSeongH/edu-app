#include <stdio.h>

int main(void)
{
    int limit = 4;
    int total = 0;
    int n = 1;

    while (n <= limit) {
        total = total + n;
        n = n + 1;
    }

    printf("total=%d\n", total);
    return 0;
}
