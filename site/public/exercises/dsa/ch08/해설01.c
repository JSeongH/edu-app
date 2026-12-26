#include <stdio.h>
#include <stdlib.h>

typedef struct Node { int key; struct Node *left, *right; } Node;

static int insert(Node **root, int key)
{
    if (*root == NULL) {
        Node *node = malloc(sizeof *node);
        if (node == NULL) return 0;
        *node = (Node){key, NULL, NULL};
        *root = node;
        return 1;
    }
    if (key == (*root)->key) return 1;
    return key < (*root)->key ? insert(&(*root)->left, key) : insert(&(*root)->right, key);
}

static void clear_tree(Node *root)
{
    if (root == NULL) return;
    clear_tree(root->left);
    clear_tree(root->right);
    free(root);
}

static int tree_height(const Node *root)
{
    if (root == NULL) return -1;
    int left = tree_height(root->left);
    int right = tree_height(root->right);
    return 1 + (left > right ? left : right);
}

int main(void)
{
    const int mixed_keys[] = {4, 2, 6, 1, 3, 5, 7};
    Node *mixed = NULL, *sorted = NULL;
    for (int i = 0; i < 7; ++i) {
        if (!insert(&mixed, mixed_keys[i]) || !insert(&sorted, i + 1)) {
            clear_tree(mixed);
            clear_tree(sorted);
            return 1;
        }
    }
    printf("empty=%d\n", tree_height(NULL));
    printf("mixed=%d\n", tree_height(mixed));
    printf("sorted=%d\n", tree_height(sorted));
    clear_tree(mixed);
    clear_tree(sorted);
    return 0;
}
