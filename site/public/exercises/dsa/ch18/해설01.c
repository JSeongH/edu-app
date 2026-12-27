#include <stdio.h>
#include <stdlib.h>

static int compare_int(const void *a, const void *b)
{
    int x = *(const int *) a;
    int y = *(const int *) b;
    return (x > y) - (x < y);
}

/* 정렬된 집 x[0..n-1]에 공유기를 가까운 두 개의 간격이 d 이상이 되게 c개 이상 놓을 수 있으면 1 */
static int can_place(const int x[], int n, int c, int d)
{
    int placed = 1, last = x[0];
    for (int i = 1; i < n; ++i) {
        if (x[i] - last >= d) {
            ++placed;
            last = x[i];
        }
    }
    return placed >= c;
}

/* can_place가 참인 가장 큰 간격 d(집이 c개 이상이고 c >= 2) */
static int max_gap(const int x[], int n, int c)
{
    int lo = 1, hi = x[n - 1] - x[0] + 1;
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (can_place(x, n, c, mid)) lo = mid + 1;
        else hi = mid;
    }
    return lo - 1;
}

static void solve(int number, int x[], int n, int c)
{
    qsort(x, (size_t) n, sizeof x[0], compare_int);
    printf("case %d: c=%d gap=%d\n", number, c, max_gap(x, n, c));
}

int main(void)
{
    int a[] = {1, 2, 8, 4, 9};
    int b[] = {5, 17, 3, 11, 20, 8};
    int far[] = {1000000000, 0};
    solve(1, a, 5, 3);
    solve(2, a, 5, 2);
    solve(3, a, 5, 5);
    solve(4, b, 6, 4);
    solve(5, far, 2, 2);
    return 0;
}
