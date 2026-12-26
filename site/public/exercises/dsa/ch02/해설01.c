#include <stdio.h>

static int find_first(const int values[], int length, int target)
{
    int low = 0;
    int high = length;
    int found = -1;
    while (low < high) {
        int mid = low + (high - low) / 2;
        if (values[mid] == target) {
            found = mid;
            high = mid;
        } else if (values[mid] < target) {
            low = mid + 1;
        } else {
            high = mid;
        }
    }
    return found;
}

int main(void)
{
    const int values[] = {2, 5, 5, 5, 9, 12};
    printf("5 -> %d\n", find_first(values, 6, 5));
    printf("12 -> %d\n", find_first(values, 6, 12));
    printf("7 -> %d\n", find_first(values, 6, 7));
    printf("empty -> %d\n", find_first(values, 0, 5));
    return 0;
}
