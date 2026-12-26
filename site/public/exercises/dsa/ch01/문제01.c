#include <stdio.h>

static int count_pairs(int n)
{
    /* TODO */
    /* i < j인 쌍 (i, j)의 수를 중첩 반복문으로 센다. */
    (void) n;
    return 0;
}

int main(void)
{
    const int sizes[] = {4, 8, 16};
    for (int i = 0; i < 3; ++i) {
        printf("n=%d pairs=%d\n", sizes[i], count_pairs(sizes[i]));
    }
    return 0;
}
