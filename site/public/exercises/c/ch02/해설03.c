#include <stdio.h>

int main(void)
{
    int score = 90;

    if (score < 0 || score > 100) {
        printf("invalid\n");
    } else if (score >= 90) {
        printf("high\n");
    } else if (score >= 70) {
        printf("mid\n");
    } else {
        printf("low\n");
    }
    return 0;
}
