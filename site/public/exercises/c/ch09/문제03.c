#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    size_t old_count = 2;
    size_t new_count = 4;
    int *values = malloc(old_count * sizeof *values);
    int *grown;

    if (values == NULL) {
        printf("allocation failed\n");
        return 1;
    }
    values[0] = 10;
    values[1] = 20;
    /* TODO */
    /* 임시 포인터로 realloc 결과를 검사하고 새 원소 두 개를 30, 40으로 채운 뒤 출력·해제한다. */
    return 0;
}
