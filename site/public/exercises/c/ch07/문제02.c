#include <stdio.h>

void add_bonus(int *score)
{
    /* TODO */
    /* 포인터 매개변수가 가리키는 점수에 5를 더한다. */
}

int main(void)
{
    int score = 72;

    add_bonus(&score);
    printf("Build\n");
    printf("score=%d\n", score);
    return 0;
}
