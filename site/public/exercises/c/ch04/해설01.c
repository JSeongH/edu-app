#include <stdio.h>

int sum_to(int limit)
{
    int n;
    int total = 0;

    for (n = 1; n <= limit; n = n + 1) {
        total = total + n;
    }
    return total;
}

int main(void)
{
    int limit = 5;
    int total = sum_to(limit);

    printf("total=%d\n", total);
    return 0;
}
