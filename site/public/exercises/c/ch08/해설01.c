#include <stdio.h>

struct StudyLog {
    char title[20];
    int minutes;
};

int main(void)
{
    struct StudyLog today = {"C", 30};

    printf("Build\n");
    printf("%s %d\n", today.title, today.minutes);
    return 0;
}
