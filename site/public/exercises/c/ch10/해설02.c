#include <stdio.h>
int main(void)
{
    FILE *in = fopen("scores.txt", "r");
    char name[20];
    int score, result, failed = 0;
    if (in == NULL) return 1;
    result = fscanf(in, "%19s %d", name, &score);
    if (ferror(in)) {
        printf("read error\n");
        failed = 1;
    } else if (result == 2) {
        printf("%s %d\n", name, score);
    } else if (result == EOF && feof(in)) {
        printf("end of file\n");
    } else {
        printf("invalid record\n");
        failed = 1;
    }
    if (fclose(in) == EOF) failed = 1;
    return failed;
}
