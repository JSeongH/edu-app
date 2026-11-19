#include <stdio.h>

int main(void)
{
    int quantity = 3;
    int price = 4;
    int total = quantity * price;

    printf("saved=%d\n", total);
    price = 6;
    /* TODO */
    /* Recalculate total after changing price. */

    printf("updated=%d\n", total);
    return 0;
}
