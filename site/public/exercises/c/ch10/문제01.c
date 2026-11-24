#include <stdio.h>
int main(void) { FILE *out=fopen("scores.txt","w"); int score=87, failed=0; if(!out)return 1; /* TODO */ if(fclose(out)==EOF)failed=1; return failed; }
