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

    /* TODO */
    /* 반복문으로 세 기록의 minutes를 total에 더한다. */
    printf("Build\n");
    printf("total=%d\n", total);
    return 0;
}
