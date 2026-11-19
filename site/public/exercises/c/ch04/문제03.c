#include <stdio.h>

int count_even(int first, int last)
{
    /* Replace the temporary return with a loop that counts even numbers. */
    /* TODO */
    return last - first;
}

int main(void)
{
    int first = 2;
    int last = 6;
    int count = count_even(first, last);

    printf("count=%d\n", count);
    return 0;
}
