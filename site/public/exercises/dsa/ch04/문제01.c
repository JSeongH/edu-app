#include <stddef.h>
#include <stdio.h>

enum { STACK_CAPACITY = 32 };
typedef struct { char data[STACK_CAPACITY]; size_t size; } Stack;

static int push(Stack *s, char value)
{
    if (s->size == STACK_CAPACITY) return 0;
    s->data[s->size++] = value;
    return 1;
}

static int pop(Stack *s, char *out)
{
    if (s->size == 0) return 0;
    *out = s->data[--s->size];
    return 1;
}

static int is_balanced(const char *text)
{
    Stack s = {{0}, 0};
    char open = '\0';
    /* TODO */
    /* 여는 괄호는 push하고, 닫는 괄호를 만나면 pop한 괄호와 짝을 비교한다. */
    /* 아래 세 줄은 빈 틀이 빌드되도록 둔 것이다. 완성할 때 지운다. */
    (void) text;
    if (push(&s, '(')) pop(&s, &open);
    return open == '\0';
}

int main(void)
{
    const char *cases[] = {"([]{})", "([)]", "((", ")", ""};
    for (int i = 0; i < 5; ++i) {
        printf("%s -> %d\n", cases[i][0] == '\0' ? "empty" : cases[i], is_balanced(cases[i]));
    }
    return 0;
}
