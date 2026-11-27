#include <stdio.h>
int main(void) { FILE *out=fopen("scores.txt","w"); int score=87, failed=0; if(!out)return 1; /* TODO */ /* out에 이름 Ada와 score를 줄바꿈과 함께 쓴다 */ if(fclose(out)==EOF)failed=1; return failed; }
