#include <stdio.h>

static int find_first(const int values[], int length, int target)
{
    /* TODO */
    /* 구간 [low, high)를 줄여 target이 처음 나오는 인덱스를 찾는다. 없으면 -1이다. */
    (void) values;
    (void) length;
    (void) target;
    return -1;
}

int main(void)
{
    const int values[] = {2, 5, 5, 5, 9, 12};
    printf("5 -> %d\n", find_first(values, 6, 5));
    printf("12 -> %d\n", find_first(values, 6, 12));
    printf("7 -> %d\n", find_first(values, 6, 7));
    printf("empty -> %d\n", find_first(values, 0, 5));
    return 0;
}
