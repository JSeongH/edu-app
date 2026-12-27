#include <limits.h>
#include <stddef.h>
#include <stdio.h>

enum { VERTEX_COUNT = 6, EDGE_CAPACITY = 16, HEAP_CAPACITY = EDGE_CAPACITY + 1 };
#define INF (LLONG_MAX / 4)

typedef struct { int from; int to; int cost; int next; } Edge;
typedef struct { int head[VERTEX_COUNT]; Edge edges[EDGE_CAPACITY]; int count; } Graph;
typedef struct { long long dist; int vertex; } Item;
typedef struct { Item data[HEAP_CAPACITY]; size_t size; } MinHeap;

static void init_graph(Graph *g)
{
    g->count = 0;
    for (int i = 0; i < VERTEX_COUNT; ++i) g->head[i] = -1;
}

/* 방향 간선 a -> b를 넣는다. 벨만-포드는 edges[0..count-1]을 간선 목록으로 쓴다 */
static int add_arc(Graph *g, int a, int b, int cost)
{
    if (a < 0 || a >= VERTEX_COUNT || b < 0 || b >= VERTEX_COUNT) return 0;
    if (g->count == EDGE_CAPACITY) return 0;
    g->edges[g->count] = (Edge){a, b, cost, g->head[a]};
    g->head[a] = g->count++;
    return 1;
}

static int push(MinHeap *h, Item item)
{
    if (h->size == (size_t) HEAP_CAPACITY) return 0;
    size_t i = h->size++;
    while (i > 0) {
        size_t parent = (i - 1) / 2;
        if (h->data[parent].dist <= item.dist) break;
        h->data[i] = h->data[parent];
        i = parent;
    }
    h->data[i] = item;
    return 1;
}

static int pop_min(MinHeap *h, Item *out)
{
    if (h->size == 0) return 0;
    *out = h->data[0];
    Item last = h->data[--h->size];
    if (h->size == 0) return 1;
    size_t i = 0;
    while (2 * i + 1 < h->size) {
        size_t child = 2 * i + 1;
        if (child + 1 < h->size && h->data[child + 1].dist < h->data[child].dist) ++child;
        if (last.dist <= h->data[child].dist) break;
        h->data[i] = h->data[child];
        i = child;
    }
    h->data[i] = last;
    return 1;
}

static void init_dist(int start, long long dist[], int previous[])
{
    for (int i = 0; i < VERTEX_COUNT; ++i) {
        dist[i] = INF;
        previous[i] = -1;
    }
    dist[start] = 0;
    previous[start] = start;
}

/* 최소 힙 다익스트라. 건너뛴 오래된 쌍의 수를 돌려주고, 힙이 넘치면 -1 */
static int dijkstra(const Graph *g, int start, long long dist[], int previous[])
{
    init_dist(start, dist, previous);
    MinHeap h = {.size = 0};
    int stale = 0;
    if (!push(&h, (Item){0, start})) return -1;
    Item top;
    while (pop_min(&h, &top)) {
        int u = top.vertex;
        if (top.dist > dist[u]) {
            ++stale;
            continue;
        }
        for (int e = g->head[u]; e != -1; e = g->edges[e].next) {
            int v = g->edges[e].to;
            long long next = dist[u] + g->edges[e].cost;
            if (next < dist[v]) {
                dist[v] = next;
                previous[v] = u;
                if (!push(&h, (Item){next, v})) return -1;
            }
        }
    }
    return stale;
}

/* 벨만-포드. 출발점에서 닿는 음수 사이클이 있으면 1, 없으면 0 */
static int bellman_ford(const Graph *g, int start, long long dist[], int previous[])
{
    init_dist(start, dist, previous);
    for (int round = 1; round <= VERTEX_COUNT - 1; ++round) {
        for (int i = 0; i < g->count; ++i) {
            const Edge *a = &g->edges[i];
            if (dist[a->from] == INF) continue;
            if (dist[a->from] + a->cost < dist[a->to]) {
                dist[a->to] = dist[a->from] + a->cost;
                previous[a->to] = a->from;
            }
        }
    }
    for (int i = 0; i < g->count; ++i) {
        const Edge *a = &g->edges[i];
        if (dist[a->from] != INF && dist[a->from] + a->cost < dist[a->to]) return 1;
    }
    return 0;
}

static void print_dist(const char *label, const long long dist[])
{
    printf("%s:", label);
    for (int i = 0; i < VERTEX_COUNT; ++i) {
        if (dist[i] == INF) printf(" INF");
        else printf(" %lld", dist[i]);
    }
    putchar('\n');
}

static void print_route(int start, int goal, const int previous[])
{
    int route[VERTEX_COUNT], count = 0;
    printf("route to %d: ", goal);
    if (previous[goal] == -1) {
        puts("none");
        return;
    }
    for (int at = goal; at != start && count < VERTEX_COUNT; at = previous[at]) route[count++] = at;
    route[count++] = start;
    for (int i = count - 1; i >= 0; --i) printf("%d%s", route[i], i == 0 ? "\n" : "->");
}

int main(void)
{
    const int arcs[][3] = {{0, 1, 4}, {0, 2, 1}, {2, 1, 2}, {1, 3, 1}, {2, 3, 5}, {3, 4, 3}, {5, 4, 1}};
    const int arc_count = (int) (sizeof arcs / sizeof arcs[0]);
    Graph g;
    long long dist[VERTEX_COUNT];
    int previous[VERTEX_COUNT];

    init_graph(&g);
    for (int i = 0; i < arc_count; ++i) {
        if (!add_arc(&g, arcs[i][0], arcs[i][1], arcs[i][2])) return 1;
    }
    int stale = dijkstra(&g, 0, dist, previous);
    print_dist("dijkstra", dist);
    printf("stale=%d\n", stale);
    print_route(0, 4, previous);
    print_route(0, 5, previous);

    g.edges[4].cost = -3; /* 2 -> 3의 비용을 -3으로 바꾼다 */
    int cycle = bellman_ford(&g, 0, dist, previous);
    print_dist("bellman-ford", dist);
    printf("negative cycle=%d\n", cycle);
    print_route(0, 4, previous);
    if (!add_arc(&g, 4, 2, -1)) return 1;
    printf("add 4->2 (-1): negative cycle=%d\n", bellman_ford(&g, 0, dist, previous));
    return 0;
}
