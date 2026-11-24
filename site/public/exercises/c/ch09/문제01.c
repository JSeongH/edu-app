#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    size_t count = 3;
    int *values = malloc(count * sizeof *values);
    size_t i;
    int total = 0;

    /* TODO */
    /* 할당 실패를 확인하고 원소를 10, 20, 30으로 채워 합계를 구한 뒤 해제한다. */
    printf("Build\n");
    printf("total=%d\n", total);
    return 0;
}
