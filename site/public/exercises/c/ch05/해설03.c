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
int max_value(const int values[], size_t length)
{
    size_t i;
    int maximum = values[0];
    for (i = 1; i < length; i = i + 1) {
        if (values[i] > maximum) {
            maximum = values[i];
        }
    }
    return maximum;
}
int main(void)
{
    int values[] = {3, 3, 3};
    size_t length = sizeof values / sizeof values[0];
    printf("Build\n");
    printf("Run\n");
    printf("sum=%d\n", sum_values(values, length));
    printf("max=%d\n", max_value(values, length));
    return 0;
}
