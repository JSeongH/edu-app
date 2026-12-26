#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>

enum { OLD_COUNT = 5, NEW_COUNT = 10 };
typedef struct Node { unsigned int key; struct Node *next; } Node;

static int insert(Node *buckets[], size_t count, unsigned int key)
{
    Node *node = malloc(sizeof *node);
    if (node == NULL) return 0;
    size_t index = key % count;
    *node = (Node){key, buckets[index]};
    buckets[index] = node;
    return 1;
}

static size_t rehash(Node *old_buckets[], size_t old_count, Node *new_buckets[], size_t new_count)
{
    size_t moved = 0;
    for (size_t i = 0; i < old_count; ++i) {
        Node *node = old_buckets[i];
        old_buckets[i] = NULL;
        while (node != NULL) {
            Node *next = node->next;
            size_t index = node->key % new_count;
            node->next = new_buckets[index];
            new_buckets[index] = node;
            node = next;
            ++moved;
        }
    }
    return moved;
}

static size_t longest(Node *buckets[], size_t count)
{
    size_t best = 0;
    for (size_t i = 0; i < count; ++i) {
        size_t length = 0;
        for (Node *p = buckets[i]; p != NULL; p = p->next) ++length;
        if (length > best) best = length;
    }
    return best;
}

static void clear(Node *buckets[], size_t count)
{
    for (size_t i = 0; i < count; ++i) {
        while (buckets[i] != NULL) {
            Node *next = buckets[i]->next;
            free(buckets[i]);
            buckets[i] = next;
        }
    }
}

int main(void)
{
    const unsigned int keys[] = {2, 7, 12, 17, 22};
    Node *old_buckets[OLD_COUNT] = {0};
    Node *new_buckets[NEW_COUNT] = {0};
    for (int i = 0; i < 5; ++i) {
        if (!insert(old_buckets, OLD_COUNT, keys[i])) {
            clear(old_buckets, OLD_COUNT);
            return 1;
        }
    }
    printf("before longest=%zu\n", longest(old_buckets, OLD_COUNT));
    size_t moved = rehash(old_buckets, OLD_COUNT, new_buckets, NEW_COUNT);
    printf("moved=%zu after longest=%zu\n", moved, longest(new_buckets, NEW_COUNT));
    clear(old_buckets, OLD_COUNT);
    clear(new_buckets, NEW_COUNT);
    return 0;
}
