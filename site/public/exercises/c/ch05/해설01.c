#include <stdio.h>
int sum_values(const int values[], size_t length)
{
    size_t i;
    int total = 0;
    for (i = 0; i < length; i = i + 1) {
        total = total + values[i];
    }
    return total;
}
int main(void)
{
    int values[] = {4, 7, 2, 9};
    size_t length = sizeof values / sizeof values[0];
    printf("Build\n");
    printf("Run\n");
    printf("sum=%d\n", sum_values(values, length));
    return 0;
}
