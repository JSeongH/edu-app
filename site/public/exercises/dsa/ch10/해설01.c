#include <stdio.h>

enum { VERTEX_COUNT = 6, EDGE_PAIRS = 5, EDGE_CAPACITY = 2 * EDGE_PAIRS };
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

static void dfs(const Graph *g, int v, int visited[])
{
    visited[v] = 1;
    for (int e = g->head[v]; e != -1; e = g->edges[e].next) {
        if (!visited[g->edges[e].to]) dfs(g, g->edges[e].to, visited);
    }
}

static int count_components(const Graph *g)
{
    int visited[VERTEX_COUNT] = {0};
    int components = 0;
    for (int v = 0; v < VERTEX_COUNT; ++v) {
        if (!visited[v]) {
            dfs(g, v, visited);
            ++components;
        }
    }
    return components;
}

int main(void)
{
    Graph g;
    init_graph(&g);
    if (!add_edge(&g, 0, 1) || !add_edge(&g, 1, 2) || !add_edge(&g, 3, 4)) return 1;
    printf("components=%d\n", count_components(&g));
    if (!add_edge(&g, 2, 3)) return 1;
    printf("after 2-3: components=%d\n", count_components(&g));
    return 0;
}
