#include <stdio.h>

int count_even(int first, int last)
{
    int n;
    int count = 0;

    for (n = first; n <= last; n = n + 1) {
        if (n % 2 == 0) {
            count = count + 1;
        }
    }
    return count;
}

int main(void)
{
    int first = 2;
    int last = 6;
    int count = count_even(first, last);

    printf("count=%d\n", count);
    return 0;
}
