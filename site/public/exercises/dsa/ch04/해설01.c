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
    for (; *text != '\0'; ++text) {
        char c = *text;
        if (c == '(' || c == '[' || c == '{') {
            if (!push(&s, c)) return 0;
        } else if (c == ')' || c == ']' || c == '}') {
            char open;
            if (!pop(&s, &open)) return 0;
            if (c == ')' && open != '(') return 0;
            if (c == ']' && open != '[') return 0;
            if (c == '}' && open != '{') return 0;
        }
    }
    return s.size == 0;
}

int main(void)
{
    const char *cases[] = {"([]{})", "([)]", "((", ")", ""};
    for (int i = 0; i < 5; ++i) {
        printf("%s -> %d\n", cases[i][0] == '\0' ? "empty" : cases[i], is_balanced(cases[i]));
    }
    return 0;
}
