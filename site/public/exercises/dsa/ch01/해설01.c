#include <stdio.h>

static int count_pairs(int n)
{
    int pairs = 0;
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            ++pairs;
        }
    }
    return pairs;
}

int main(void)
{
    const int sizes[] = {4, 8, 16};
    for (int i = 0; i < 3; ++i) {
        printf("n=%d pairs=%d\n", sizes[i], count_pairs(sizes[i]));
    }
    return 0;
}
