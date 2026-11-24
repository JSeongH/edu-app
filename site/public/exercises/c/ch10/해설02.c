#include <stdio.h>
int main(void) { FILE *in=fopen("scores.txt","r"); char name[20]; int score,result; if(!in)return 1; result=fscanf(in,"%19s %d",name,&score); if(result==2)printf("%s %d\n",name,score); else if(result==EOF&&ferror(in))printf("read error\n"); else if(result==EOF&&feof(in))printf("end of file\n"); else printf("invalid record\n"); if(fclose(in)==EOF)return 1; return 0; }
