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

    for (i = 0; i < 3; i = i + 1) {
        if (logs[i].status == STATUS_DONE) {
            done = done + 1;
        }
    }
    printf("Build\n");
    printf("done=%d\n", done);
    return 0;
}
