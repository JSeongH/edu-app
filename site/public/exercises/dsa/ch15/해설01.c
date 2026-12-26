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
    if (s->parent[x] == x) return x;
    s->parent[x] = find(s, s->parent[x]);
    return s->parent[x];
}

/* 두 집합을 합치면 1, 이미 같은 집합이면 0 */
static int unite(Sets *s, int a, int b)
{
    a = find(s, a);
    b = find(s, b);
    if (a == b) return 0;
    if (s->size[a] < s->size[b]) {
        int t = a;
        a = b;
        b = t;
    }
    s->parent[b] = a;
    s->size[a] += s->size[b];
    s->groups -= 1;
    return 1;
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
