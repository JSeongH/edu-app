#include <stdio.h>

int main(void)
{
    int temperature = 18;

    if (temperature >= 18 && temperature <= 26) {
        printf("in range\n");
    } else {
        printf("out of range\n");
    }
    return 0;
}
