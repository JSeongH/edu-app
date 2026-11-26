#include <stdio.h>
int max_value(const int values[], size_t length)
{
    size_t i;
    int maximum = values[0];
    /* TODO */
    return maximum;
}
int main(void)
{
    int values[] = {-8, -3, -5};
    size_t length = sizeof values / sizeof values[0];
    printf("Build\n");
    printf("Run\n");
    printf("max=%d\n", max_value(values, length));
    return 0;
}
