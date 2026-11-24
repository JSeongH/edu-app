#include <stdio.h>

enum Status { STATUS_PLANNED, STATUS_DONE };

struct StudyLog {
    char title[20];
    int minutes;
    enum Status status;
};

int main(void)
{
    struct StudyLog logs[3] = {
        {"C", 30, STATUS_DONE},
        {"Math", 25, STATUS_PLANNED},
        {"Read", 20, STATUS_DONE}
    };
    int i;
    int done = 0;

    /* TODO */
    /* 반복문과 열거 상수로 STATUS_DONE인 기록 수를 센다. */
    printf("Build\n");
    printf("done=%d\n", done);
    return 0;
}
