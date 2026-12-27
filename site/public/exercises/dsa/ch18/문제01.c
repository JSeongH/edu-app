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
    /* TODO */
    /* x[0]에 먼저 놓고, 마지막으로 놓은 집과의 거리 x[i] - last가 d 이상인 집마다 놓은 뒤 개수를 c와 비교한다. */
    (void) x;
    (void) n;
    (void) c;
    (void) d;
    return 0;
}

/* can_place가 참인 가장 큰 간격 d(집이 c개 이상이고 c >= 2) */
static int max_gap(const int x[], int n, int c)
{
    /* TODO */
    /* lo = 1, hi = x[n - 1] - x[0] + 1에서 can_place가 거짓인 첫 간격을 찾고 1을 뺀다(18-2절 표의 둘째 꼴). */
    (void) x;
    (void) n;
    (void) c;
    (void) can_place;   /* 완성하면 이 줄을 지운다 */
    return 0;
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
