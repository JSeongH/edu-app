#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int *data;
    size_t length;
    size_t capacity;
} IntVector;

static size_t remove_all(IntVector *v, int value)
{
    /* TODO */
    /* 배열을 한 번만 훑어 value를 모두 지우고, 지운 개수를 돌려준다. */
    (void) v;
    (void) value;
    return 0;
}

static void print_result(const IntVector *v, size_t removed)
{
    for (size_t i = 0; i < v->length; ++i) printf("%d ", v->data[i]);
    printf("removed=%zu\n", removed);
}

int main(void)
{
    const int first[] = {10, 20, 10, 30, 10};
    IntVector v = {malloc(sizeof first), 5, 5};
    if (v.data == NULL) return 1;
    for (size_t i = 0; i < v.length; ++i) v.data[i] = first[i];

    size_t removed = remove_all(&v, 10);
    print_result(&v, removed);
    removed = remove_all(&v, 99);
    print_result(&v, removed);
    free(v.data);
    return 0;
}
