#include <stdio.h>
#include <string.h>
#include "ledger.h"

static int report(LedgerResult result)
{
    if (result == LEDGER_IO)
        fprintf(stderr, "file error; run init first or check access\n");
    else if (result == LEDGER_FORMAT)
        fprintf(stderr, "invalid record\n");
    else if (result == LEDGER_FULL)
        fprintf(stderr, "record limit reached\n");
    return 1;
}

int main(int argc, char *argv[])
{
    const char *path = "expenses.txt";
    Ledger ledger;
    LedgerResult result;
    long amount;
    int i;
    if (argc == 2 && strcmp(argv[1], "init") == 0) {
        FILE *file = fopen(path, "a");
        if (file == NULL) return report(LEDGER_IO);
        if (fclose(file) == EOF) return report(LEDGER_IO);
        printf("ready\n");
        return 0;
    }
    if (argc == 4 && strcmp(argv[1], "add") == 0) {
        if (!valid_label(argv[2]) || !parse_amount(argv[3], &amount)) {
            fprintf(stderr, "label: 1..19 ASCII letters; amount: 1..1000000\n");
            return 2;
        }
        result = ledger_add(path, argv[2], amount);
        if (result != LEDGER_OK) return report(result);
        printf("added\n");
        return 0;
    }
    if (argc == 2 && strcmp(argv[1], "list") == 0) {
        result = ledger_load(path, &ledger);
        if (result != LEDGER_OK) return report(result);
        for (i = 0; i < ledger.count; i++)
            printf("%s %ld\n", ledger.items[i].label, ledger.items[i].amount);
        printf("count=%d total=%ld\n", ledger.count, ledger_total(&ledger));
        return 0;
    }
    fprintf(stderr, "usage: ledger init | add LABEL AMOUNT | list\n");
    return 2;
}
