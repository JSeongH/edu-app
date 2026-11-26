#include <stdio.h>
int main(void)
{
    FILE *in = NULL;
    char name[20];
    int score, result, failed = 0;
    /* TODO: scores.txt를 읽기 모드로 열어 in에 저장한다. */
    /* TODO */
    if (in == NULL) return 1;
    result = fscanf(in, "%19s %d", name, &score);
    /* TODO: ferror를 먼저 확인한 뒤 정상 기록, 파일 끝, 형식 오류를 구분한다.
       정상 기록은 name과 score를 출력한다. 오류 때는 failed를 1로 바꾼다. */
    /* TODO */
    (void)result;
    if (fclose(in) == EOF) failed = 1;
    return failed;
}
