#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    size_t count = 3;
    int *values = malloc(count * sizeof *values);
    size_t i;
    int total = 0;

    printf("Build\n");
    if (values == NULL) {
        printf("allocation failed\n");
        return 1;
    }
    for (i = 0; i < count; i = i + 1) {
        values[i] = (int)(i + 1) * 10;
        total = total + values[i];
    }
    printf("total=%d\n", total);
    free(values);
    return 0;
}
