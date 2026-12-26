#include <stddef.h>
#include <stdio.h>

typedef struct { const char *name; int score; } Student;

static void sort_by_score(Student students[], size_t n)
{
    /* TODO */
    /* 점수 오름차순으로 정렬한다. 점수가 같으면 입력 순서를 지킨다. */
    (void) students;
    (void) n;
}

int main(void)
{
    Student students[] = {{"Kim", 80}, {"Lee", 95}, {"Park", 80}, {"Choi", 70}};
    size_t n = sizeof students / sizeof students[0];
    sort_by_score(students, n);
    for (size_t i = 0; i < n; ++i) printf("%s %d\n", students[i].name, students[i].score);
    return 0;
}
