#include <stdio.h>

int main(void)
{
    int items = 17;
    int capacity = 4;

    printf("boxes=%d left=%d\n", items / capacity, items % capacity);
    return 0;
}
