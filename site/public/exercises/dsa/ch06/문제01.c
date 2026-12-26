#include <stdio.h>
#include <stdlib.h>

typedef struct Node {
    int value;
    struct Node *next;
} Node;

static int push_front(Node **head, int value)
{
    Node *node = malloc(sizeof *node);
    if (node == NULL) return 0;
    node->value = value;
    node->next = *head;
    *head = node;
    return 1;
}

static Node *reverse_list(Node *head)
{
    /* TODO */
    /* 다음 노드 주소를 저장한 뒤 next가 앞 노드를 가리키게 바꾼다. 새 머리를 돌려준다. */
    return head;
}

static void print_list(const Node *head)
{
    while (head != NULL) {
        printf("%d%s", head->value, head->next == NULL ? "\n" : " ");
        head = head->next;
    }
}

static void clear_list(Node *head)
{
    while (head != NULL) {
        Node *next = head->next;
        free(head);
        head = next;
    }
}

int main(void)
{
    Node *head = NULL;
    for (int value = 4; value >= 1; --value) {
        if (!push_front(&head, value)) {
            clear_list(head);
            return 1;
        }
    }
    print_list(head);
    head = reverse_list(head);
    print_list(head);
    clear_list(head);
    printf("empty reversed=%s\n", reverse_list(NULL) == NULL ? "NULL" : "not NULL");
    return 0;
}
