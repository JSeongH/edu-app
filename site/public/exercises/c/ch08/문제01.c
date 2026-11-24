#include <stdio.h>

struct StudyLog {
    /* TODO */
    /* 제목을 담을 문자 배열과 공부 시간을 분으로 저장할 멤버를 선언한다. */
};

int main(void)
{
    struct StudyLog today = {"C", 30};

    printf("Build\n");
    printf("%s %d\n", today.title, today.minutes);
    return 0;
}
