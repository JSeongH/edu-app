#include <stddef.h>
#include <stdio.h>

typedef struct { const char *name; int score; } Student;

static void sort_by_score(Student students[], size_t n)
{
    for (size_t i = 1; i < n; ++i) {
        Student key = students[i];
        size_t j = i;
        while (j > 0 && students[j - 1].score > key.score) {
            students[j] = students[j - 1];
            --j;
        }
        students[j] = key;
    }
}

int main(void)
{
    Student students[] = {{"Kim", 80}, {"Lee", 95}, {"Park", 80}, {"Choi", 70}};
    size_t n = sizeof students / sizeof students[0];
    sort_by_score(students, n);
    for (size_t i = 0; i < n; ++i) printf("%s %d\n", students[i].name, students[i].score);
    return 0;
}
