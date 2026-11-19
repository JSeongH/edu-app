#include <stdio.h>

int rectangle_perimeter(int width, int height);

int main(void)
{
    int width = 3;
    int height = 4;
    int perimeter = rectangle_perimeter(width, height);

    printf("perimeter=%d\n", perimeter);
    return 0;
}

int rectangle_perimeter(int width, int height)
{
    /* Replace the temporary return with the sum of all four side lengths. */
    /* TODO */
    return width + height;
}
