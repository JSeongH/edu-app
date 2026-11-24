#include <stdio.h>
#include "ledger.h"
int main(void)
{
    long value = 9;
    int ok = parse_amount("0", &value);
    printf("ok=%d value=%ld\n", ok, value);
    ok = 0 /* TODO */;
    printf("ok=%d value=%ld\n", ok, value);
    return 0;
}
