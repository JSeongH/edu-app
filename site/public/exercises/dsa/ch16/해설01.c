#include <stdio.h>
#include <stdlib.h>

enum { MAX_BALLOONS = 8 };

typedef struct { int start, end; } Balloon;

/* 끝 좌표가 작은 순, 같으면 시작 좌표가 작은 순 */
static int by_end(const void *p, const void *q)
{
    const Balloon *a = p, *b = q;
    if (a->end != b->end) return (a->end > b->end) - (a->end < b->end);
    return (a->start > b->start) - (a->start < b->start);
}

/* 끝 좌표 순으로 정렬된 풍선을 모두 터뜨리는 최소 화살 수. 쏜 위치를 at에 적는다 */
static int min_arrows(const Balloon b[], int n, int at[])
{
    int count = 0;
    for (int i = 0; i < n; ++i) {
        if (count == 0 || b[i].start > at[count - 1]) {
            at[count] = b[i].end;
            ++count;
        }
    }
    return count;
}

static void solve(int number, Balloon b[], int n)
{
    int at[MAX_BALLOONS];
    qsort(b, (size_t) n, sizeof b[0], by_end);
    int count = min_arrows(b, n, at);
    printf("case %d: arrows=%d at", number, count);
    for (int i = 0; i < count; ++i) printf(" %d", at[i]);
    putchar('\n');
}

int main(void)
{
    Balloon a[] = {{10, 16}, {2, 8}, {1, 6}, {7, 12}};
    Balloon b[] = {{1, 2}, {3, 4}, {5, 6}, {7, 8}};
    Balloon c[] = {{1, 2}, {2, 3}, {3, 4}, {4, 5}};
    Balloon d[] = {{1, 10}, {2, 3}, {4, 5}};
    solve(1, a, 4);
    solve(2, b, 4);
    solve(3, c, 4);
    solve(4, d, 3);
    return 0;
}
