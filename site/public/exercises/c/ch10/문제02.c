#include <stdio.h>
int main(void) { FILE *in; char name[20]; int score,result; /* TODO */ if(!in)return 1; result=fscanf(in,"%19s %d",name,&score); if(result==2)printf("%s %d\n",name,score); /* TODO */ return 0; }
