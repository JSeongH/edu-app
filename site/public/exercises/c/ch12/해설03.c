#include <stdio.h>
#include "ledger.h"
int main(void)
{
    FILE *file = fopen("practice.txt", "w");
    Ledger data;
    LedgerResult result;
    if (file == NULL) return 1;
    if (fprintf(file, "food 1200\nbus 800\n") < 0) { fclose(file); return 1; }
    if (fclose(file) == EOF) return 1;
    result = ledger_load("practice.txt", &data);
    if (result != LEDGER_OK) return 1;
    printf("count=%d total=%ld\n", data.count, ledger_total(&data));
    return 0;
}
