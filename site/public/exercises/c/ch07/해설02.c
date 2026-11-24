#include <stdio.h>

void add_bonus(int *score)
{
    *score = *score + 5;
}

int main(void)
{
    int score = 72;

    add_bonus(&score);
    printf("Build\n");
    printf("score=%d\n", score);
    return 0;
}
