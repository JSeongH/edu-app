#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    size_t old_count = 2;
    size_t new_count = 4;
    int *values = malloc(old_count * sizeof *values);
    int *grown;

    printf("Build\n");
    if (values == NULL) {
        printf("allocation failed\n");
        return 1;
    }
    values[0] = 10;
    values[1] = 20;
    grown = realloc(values, new_count * sizeof *values);
    if (grown == NULL) {
        free(values);
        printf("resize failed\n");
        return 1;
    }
    values = grown;
    values[2] = 30;
    values[3] = 40;
    printf("%d %d %d %d\n", values[0], values[1], values[2], values[3]);
    free(values);
    return 0;
}
