#include <stdio.h>
#include "ledger.h"
int main(void)
{
    long value = 9;
    int ok = parse_amount("0", &value);
    printf("ok=%d value=%ld\n", ok, value);
    ok = parse_amount("2500", &value);
    printf("ok=%d value=%ld\n", ok, value);
    return 0;
}
