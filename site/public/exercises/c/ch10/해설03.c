#include <stdio.h>
int main(void)
{
    FILE *in = fopen("scores.txt", "r");
    char name[20];
    int score, result, total = 0, count = 0;
    if (in == NULL) return 1;
    while ((result = fscanf(in, "%19s %d", name, &score)) == 2) {
        total += score;
        count++;
    }
    if (ferror(in)) {
        printf("read error\n");
        fclose(in);
        return 1;
    }
    if (result != EOF) {
        printf("invalid record\n");
        fclose(in);
        return 1;
    }
    printf("count=%d total=%d\n", count, total);
    if (fclose(in) == EOF) return 1;
    return 0;
}
