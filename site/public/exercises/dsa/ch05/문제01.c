#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *data;
    size_t capacity;
    size_t head;
    size_t size;
} Queue;

static int grow(Queue *q)
{
    /* TODO */
    /* 두 배 크기의 배열에 큐 순서대로 옮긴다. 성공하면 이전 배열을 해제하고 1을 돌려준다. */
    (void) q;
    return 0;
}

static int enqueue(Queue *q, int value)
{
    if (q->size == q->capacity && !grow(q)) return 0;
    q->data[(q->head + q->size) % q->capacity] = value;
    ++q->size;
    return 1;
}

static int dequeue(Queue *q, int *out)
{
    if (q->size == 0) return 0;
    *out = q->data[q->head];
    q->head = (q->head + 1) % q->capacity;
    --q->size;
    return 1;
}

int main(void)
{
    Queue q = {malloc(4 * sizeof(int)), 4, 0, 0};
    int value;
    if (q.data == NULL) return 1;
    for (int i = 1; i <= 4; ++i) enqueue(&q, i * 10);
    dequeue(&q, &value);
    dequeue(&q, &value);
    enqueue(&q, 50);
    enqueue(&q, 60);
    printf("before: capacity=%zu head=%zu\n", q.capacity, q.head);
    if (!enqueue(&q, 70)) puts("enqueue failed");
    printf("after: capacity=%zu head=%zu\n", q.capacity, q.head);
    while (dequeue(&q, &value)) printf("%d%s", value, q.size == 0 ? "\n" : " ");
    free(q.data);
    return 0;
}
