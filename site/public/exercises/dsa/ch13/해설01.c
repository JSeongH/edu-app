#include <stdio.h>

enum { MAX_N = 20 };

/* index번 원소부터 넣을지 말지 정한다. picked는 지금까지 고른 원소 수다. */
static int count_recursive(const int values[], int n, int index, int sum, int picked, int target)
{
    if (index == n) return picked > 0 && sum == target;
    return count_recursive(values, n, index + 1, sum + values[index], picked + 1, target)
         + count_recursive(values, n, index + 1, sum, picked, target);
}

/* 0이 아닌 mask마다 켜진 비트의 원소를 더한다. */
static int count_by_mask(const int values[], int n, int target)
{
    int count = 0;
    for (unsigned mask = 1; mask < (1u << n); ++mask) {
        int sum = 0;
        for (int i = 0; i < n; ++i) {
            if (mask & (1u << i)) sum += values[i];
        }
        if (sum == target) ++count;
    }
    return count;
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
