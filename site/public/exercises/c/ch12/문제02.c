#include <stdio.h>
#include "ledger.h"
int main(void)
{
    Ledger data = {0};
    data.items[0].amount = 1200;
    data.items[1].amount = 800;
    data.count = 2;
    printf("total=%ld\n", 0L /* TODO */);
    (void)data;
    return 0;
}
