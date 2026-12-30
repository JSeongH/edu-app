#include <unistd.h>

int main(void)
{
    const char msg[] = "hello\n";
    ssize_t n = write(1, msg, sizeof msg - 1);
    ssize_t bad = write(99, msg, 1);
    return (n == 6 && bad == -1) ? 0 : 1;
}
