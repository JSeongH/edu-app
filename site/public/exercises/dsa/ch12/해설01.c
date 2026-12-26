#include <stdio.h>

enum { VERTEX_COUNT = 6, EDGE_PAIRS = 8, EDGE_CAPACITY = 2 * EDGE_PAIRS };
typedef struct { int to; int next; } Edge;
typedef struct { int head[VERTEX_COUNT]; Edge edges[EDGE_CAPACITY]; int count; } Graph;

static void init_graph(Graph *g)
{
    g->count = 0;
    for (int i = 0; i < VERTEX_COUNT; ++i) g->head[i] = -1;
}

static int add_edge(Graph *g, int a, int b)
{
    if (a < 0 || a >= VERTEX_COUNT || b < 0 || b >= VERTEX_COUNT) return 0;
    if (g->count + 2 > EDGE_CAPACITY) return 0;
    g->edges[g->count] = (Edge){b, g->head[a]};
    g->head[a] = g->count++;
    g->edges[g->count] = (Edge){a, g->head[b]};
    g->head[b] = g->count++;
    return 1;
}

/* closed는 들어갈 수 없는 장소 번호다. 닫힌 장소가 없으면 -1이다. */
static void shortest_paths(const Graph *g, int start, int closed, int distance[], int previous[])
{
    for (int i = 0; i < VERTEX_COUNT; ++i) {
        distance[i] = -1;
        previous[i] = -1;
    }
    if (start < 0 || start >= VERTEX_COUNT || start == closed) return;
    int queue[VERTEX_COUNT];
    int front = 0, back = 0;
    distance[start] = 0;
    previous[start] = start;
    queue[back++] = start;
    while (front < back) {
        int v = queue[front++];
        for (int e = g->head[v]; e != -1; e = g->edges[e].next) {
            int to = g->edges[e].to;
            if (to != closed && distance[to] == -1) {
                distance[to] = distance[v] + 1;
                previous[to] = v;
                queue[back++] = to;
            }
        }
    }
}

static int count_within(const int distance[], int limit)
{
    int count = 0;
    for (int i = 0; i < VERTEX_COUNT; ++i) {
        if (distance[i] != -1 && distance[i] <= limit) ++count;
    }
    return count;
}

static int make_route(int start, int goal, const int previous[], int route[])
{
    int reverse[VERTEX_COUNT];
    int count = 0, at = goal;
    if (start < 0 || start >= VERTEX_COUNT || goal < 0 || goal >= VERTEX_COUNT) return 0;
    if (previous[goal] == -1) return 0;
    while (at != start && count < VERTEX_COUNT) {
        reverse[count++] = at;
        at = previous[at];
        if (at < 0 || at >= VERTEX_COUNT) return 0;
    }
    if (at != start || count == VERTEX_COUNT) return 0;
    reverse[count++] = start;
    for (int i = 0; i < count; ++i) route[i] = reverse[count - 1 - i];
    return count;
}

static void show(const Graph *g, const char *label, int start, int goal, int closed)
{
    const char *names[VERTEX_COUNT] = {"Gate", "Library", "Cafe", "Lab", "Dorm", "Gym"};
    int distance[VERTEX_COUNT], previous[VERTEX_COUNT], route[VERTEX_COUNT];
    shortest_paths(g, start, closed, distance, previous);
    int count = make_route(start, goal, previous, route);
    if (count == 0) {
        printf("%s: no route\n", label);
        return;
    }
    printf("%s: distance=%d route=", label, distance[goal]);
    for (int i = 0; i < count; ++i) printf("%s%s", i == 0 ? "" : "->", names[route[i]]);
    putchar('\n');
}

int main(void)
{
    Graph g;
    int distance[VERTEX_COUNT], previous[VERTEX_COUNT];
    init_graph(&g);
    if (!add_edge(&g, 0, 1) || !add_edge(&g, 0, 2) || !add_edge(&g, 1, 3) ||
        !add_edge(&g, 2, 3) || !add_edge(&g, 3, 4) || !add_edge(&g, 2, 5)) return 1;
    show(&g, "open", 0, 4, -1);
    show(&g, "Cafe closed", 0, 4, 2);
    show(&g, "Lab closed", 0, 4, 3);
    show(&g, "same place", 0, 0, -1);
    shortest_paths(&g, 0, -1, distance, previous);
    printf("within 1: %d places\n", count_within(distance, 1));
    return 0;
}
