#include <stdio.h>

enum { MAX_N = 20 };

/* index번 원소부터 넣을지 말지 정한다. picked는 지금까지 고른 원소 수다. */
static int count_recursive(const int values[], int n, int index, int sum, int picked, int target)
{
    /* TODO */
    /* index번 원소를 넣는 경우와 넣지 않는 경우의 수를 더한다. index가 n이면 picked가 양수이고 합이 target인지 본다. */
    (void) values;
    (void) n;
    (void) index;
    (void) sum;
    (void) picked;
    (void) target;
    return 0;
}

/* 0이 아닌 mask마다 켜진 비트의 원소를 더한다. */
static int count_by_mask(const int values[], int n, int target)
{
    /* TODO */
    /* 마스크 1부터 (1u << n) - 1까지 켜진 비트의 원소를 더해 합이 target인 마스크를 센다. */
    (void) values;
    (void) n;
    (void) target;
    return 0;
}

static void report(const int values[], int n, int target)
{
    if (n < 1 || n > MAX_N) return;
    printf("n=%d target=%d recursive=%d bitmask=%d\n", n, target,
           count_recursive(values, n, 0, 0, 0, target), count_by_mask(values, n, target));
}

int main(void)
{
    const int a[] = {4, -1, 3, -2, 1};
    const int b[] = {-3, 3};
    report(a, 5, 2);
    report(a, 5, 0);
    report(b, 2, 0);
    return 0;
}
