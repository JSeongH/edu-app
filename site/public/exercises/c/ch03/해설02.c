#include <stdio.h>

int main(void)
{
    int limit = 8;
    int total = 0;
    int n;

    for (n = 3; n <= limit; n = n + 3) {
        total = total + n;
    }

    printf("total=%d\n", total);
    return 0;
}
