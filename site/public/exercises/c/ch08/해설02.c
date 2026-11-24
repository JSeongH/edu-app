#include <stdio.h>

struct StudyLog {
    char title[20];
    int minutes;
};

int main(void)
{
    struct StudyLog logs[3] = {
        {"C", 30}, {"Math", 25}, {"Read", 20}
    };
    int i;
    int total = 0;

    for (i = 0; i < 3; i = i + 1) {
        total = total + logs[i].minutes;
    }
    printf("Build\n");
    printf("total=%d\n", total);
    return 0;
}
