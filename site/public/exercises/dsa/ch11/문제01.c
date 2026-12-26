#include <stddef.h>
#include <stdio.h>

enum { HEAP_CAPACITY = 16 };
typedef struct { int data[HEAP_CAPACITY]; size_t size; } MinHeap;

static int push(MinHeap *h, int value)
{
    if (h->size == (size_t) HEAP_CAPACITY) return 0;
    size_t i = h->size++;
    while (i > 0) {
        size_t parent = (i - 1) / 2;
        if (h->data[parent] <= value) break;
        h->data[i] = h->data[parent];
        i = parent;
    }
    h->data[i] = value;
    return 1;
}

static int pop_min(MinHeap *h, int *out)
{
    if (h->size == 0) return 0;
    *out = h->data[0];
    int last = h->data[--h->size];
    if (h->size == 0) return 1;

    size_t i = 0;
    while (2 * i + 1 < h->size) {
        size_t child = 2 * i + 1;
        if (child + 1 < h->size && h->data[child + 1] < h->data[child]) ++child;
        if (last <= h->data[child]) break;
        h->data[i] = h->data[child];
        i = child;
    }
    h->data[i] = last;
    return 1;
}

static int is_min_heap(const int data[], size_t size)
{
    /* TODO */
    /* 인덱스 1부터 각 값이 부모보다 작지 않은지 확인한다. */
    (void) data;
    (void) size;
    return 0;
}

static int sort_with_heap(int values[], size_t n)
{
    MinHeap h = {{0}, 0};
    /* TODO */
    /* 용량을 확인하고, 값을 모두 push한 다음 pop_min으로 꺼내 values에 다시 쓴다. */
    /* 아래 두 줄은 빈 틀이 빌드되도록 둔 것이다. 완성할 때 지운다. */
    if (n > 0 && push(&h, values[0])) pop_min(&h, &values[0]);
    return 1;
}

int main(void)
{
    const int valid[] = {2, 3, 5, 7};
    const int broken[] = {2, 7, 5, 3};
    int values[] = {7, 2, 9, 1, 4};
    printf("valid=%d broken=%d\n", is_min_heap(valid, 4), is_min_heap(broken, 4));
    if (!sort_with_heap(values, 5)) return 1;
    for (int i = 0; i < 5; ++i) printf("%s%d", i == 0 ? "" : " ", values[i]);
    putchar('\n');
    return 0;
}
