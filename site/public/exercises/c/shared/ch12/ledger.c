#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include "ledger.h"

int parse_amount(const char *text, long *out)
{
    const char *p;
    char *end;
    long value;
    if (*text == '\0') return 0;
    for (p = text; *p != '\0'; p++) {
        if (*p < '0' || *p > '9') return 0;
    }
    errno = 0;
    value = strtol(text, &end, 10);
    if (errno == ERANGE || *end != '\0' ||
        value < 1 || value > MAX_AMOUNT) return 0;
    *out = value;
    return 1;
}

int valid_label(const char *text)
{
    size_t i, length = strlen(text);
    if (length == 0 || length >= LABEL_SIZE) return 0;
    for (i = 0; i < length; i++) {
        char c = text[i];
        if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z'))) return 0;
    }
    return 1;
}

static int parse_line(char *line, Expense *out)
{
    char *space;
    size_t length = strlen(line);
    long amount;
    if (length == 0 || line[length - 1] != '\n') return 0;
    line[--length] = '\0';
    if (length > 0 && line[length - 1] == '\r') line[--length] = '\0';
    space = strchr(line, ' ');
    if (space == NULL) return 0;
    *space = '\0';
    if (!valid_label(line) || !parse_amount(space + 1, &amount)) return 0;
    strcpy(out->label, line);
    out->amount = amount;
    return 1;
}

LedgerResult ledger_load(const char *path, Ledger *out)
{
    FILE *file = fopen(path, "rb");
    Ledger temp = {0};
    LedgerResult result = LEDGER_OK;
    char line[80];
    if (file == NULL) return LEDGER_IO;
    while (fgets(line, sizeof line, file) != NULL) {
        Expense item;
        if (!parse_line(line, &item)) { result = LEDGER_FORMAT; break; }
        if (temp.count == LEDGER_CAPACITY) { result = LEDGER_FULL; break; }
        temp.items[temp.count++] = item;
    }
    if (ferror(file)) result = LEDGER_IO;
    if (fclose(file) == EOF) result = LEDGER_IO;
    if (result == LEDGER_OK) *out = temp;
    return result;
}

LedgerResult ledger_add(const char *path, const char *label, long amount)
{
    Ledger current;
    LedgerResult result;
    FILE *file;
    int failed = 0;
    if (!valid_label(label) || amount < 1 || amount > MAX_AMOUNT)
        return LEDGER_FORMAT;
    result = ledger_load(path, &current);
    if (result != LEDGER_OK) return result;
    if (current.count == LEDGER_CAPACITY) return LEDGER_FULL;
    file = fopen(path, "a");
    if (file == NULL) return LEDGER_IO;
    if (fprintf(file, "%s %ld\n", label, amount) < 0) failed = 1;
    if (fclose(file) == EOF) failed = 1;
    return failed ? LEDGER_IO : LEDGER_OK;
}

long ledger_total(const Ledger *ledger)
{
    int i;
    long total = 0;
    for (i = 0; i < ledger->count; i++) total += ledger->items[i].amount;
    return total;
}
