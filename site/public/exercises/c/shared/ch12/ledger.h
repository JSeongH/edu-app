#ifndef EDU_LEDGER_H
#define EDU_LEDGER_H

#define LEDGER_CAPACITY 100
#define LABEL_SIZE 20
#define MAX_AMOUNT 1000000L

typedef struct {
    char label[LABEL_SIZE];
    long amount;
} Expense;

typedef struct {
    Expense items[LEDGER_CAPACITY];
    int count;
} Ledger;

typedef enum {
    LEDGER_OK, LEDGER_IO, LEDGER_FORMAT, LEDGER_FULL
} LedgerResult;

/* Output parameters are changed only on success. */
int parse_amount(const char *text, long *out);
int valid_label(const char *text);
LedgerResult ledger_load(const char *path, Ledger *out);
LedgerResult ledger_add(const char *path, const char *label, long amount);
/* Requires 0 <= count <= 100 and amounts in 1..1000000. */
long ledger_total(const Ledger *ledger);

#endif
