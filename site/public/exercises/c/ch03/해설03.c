#include <stdio.h>

int main(void)
{
    int first = 2;
    int last = 4;
    int rows = 0;
    int n;

    for (n = first; n <= last; n = n + 1) {
        printf("%d %d\n", n, n * n);
        rows = rows + 1;
    }

    printf("rows=%d\n", rows);
    return 0;
}
