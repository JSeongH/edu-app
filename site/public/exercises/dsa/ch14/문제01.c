#include <stdio.h>

enum { MAX_AMOUNT = 100, INF = 1000000 };

/* coins로 amount를 만드는 최소 동전 수. 만들 수 없으면 -1 */
static int min_coins(const int coins[], int count, int amount)
{
    /* TODO */
    /* best[0] = 0에서 시작해 금액 a마다 best[a - 동전] + 1의 최솟값을 구한다. 만들 수 없으면 -1을 돌려준다. */
    (void) coins;
    (void) count;
    (void) amount;
    return -1;
}

/* 순서를 구분하지 않고 amount를 만드는 동전 조합의 수 */
static long long count_ways(const int coins[], int count, int amount)
{
    /* TODO */
    /* ways[0] = 1에서 시작해 바깥 반복은 동전, 안쪽 반복은 금액으로 경우의 수를 더한다. */
    (void) coins;
    (void) count;
    (void) amount;
    return 0;
}

/* 큰 동전부터 최대한 쓴다. coins는 오름차순이라고 본다. */
static int greedy_coins(const int coins[], int count, int amount)
{
    int used = 0;
    for (int i = count - 1; i >= 0; --i) {
        used += amount / coins[i];
        amount %= coins[i];
    }
    return amount == 0 ? used : -1;
}

int main(void)
{
    const int coins[] = {1, 4, 6};
    const int amounts[] = {8, 12, 0};
    for (int i = 0; i < 3; ++i) {
        printf("amount=%d greedy=%d min=%d ways=%lld\n", amounts[i], greedy_coins(coins, 3, amounts[i]),
               min_coins(coins, 3, amounts[i]), count_ways(coins, 3, amounts[i]));
    }
    const int even[] = {4, 6};
    printf("coins 4,6 amount=7: min=%d ways=%lld\n", min_coins(even, 2, 7), count_ways(even, 2, 7));
    return 0;
}
