#include <stdio.h>

enum { PEOPLE = 7 };

typedef struct {
    int parent[PEOPLE];
    int size[PEOPLE];
    int groups;
} Sets;

static void init_sets(Sets *s)
{
    for (int i = 0; i < PEOPLE; ++i) {
        s->parent[i] = i;
        s->size[i] = 1;
    }
    s->groups = PEOPLE;
}

/* x가 속한 집합의 대표를 찾고, 지나온 원소가 대표를 바로 가리키게 한다 */
static int find(Sets *s, int x)
{
    /* TODO */
    /* parent[x] == x이면 x가 대표다. 아니면 부모의 대표를 찾아 parent[x]에 적고 돌려준다. */
    return s->parent[x];
}

/* 두 집합을 합치면 1, 이미 같은 집합이면 0 */
static int unite(Sets *s, int a, int b)
{
    /* TODO */
    /* 두 대표가 같으면 0. 다르면 크기가 작은 쪽 대표를 큰 쪽 아래에 붙이고 size와 groups를 고친 뒤 1. */
    (void) s;
    (void) a;
    (void) b;
    return 0;
}

int main(void)
{
    const int pairs[][2] = {{0, 1}, {2, 3}, {1, 3}, {4, 5}, {0, 2}, {5, 6}};
    const int count = (int) (sizeof pairs / sizeof pairs[0]);
    Sets s;
    init_sets(&s);
    for (int i = 0; i < count; ++i) {
        int a = pairs[i][0];
        int b = pairs[i][1];
        int merged = unite(&s, a, b);
        printf("%d-%d: %s size=%d groups=%d\n", a, b, merged ? "merged" : "already", s.size[find(&s, a)], s.groups);
    }
    printf("same(0,3)=%d same(3,6)=%d\n", find(&s, 0) == find(&s, 3), find(&s, 3) == find(&s, 6));
    return 0;
}
