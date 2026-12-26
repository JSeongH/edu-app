#include <stdio.h>

enum { MAX_AMOUNT = 100, INF = 1000000 };

/* coins로 amount를 만드는 최소 동전 수. 만들 수 없으면 -1 */
static int min_coins(const int coins[], int count, int amount)
{
    int best[MAX_AMOUNT + 1];
    if (amount < 0 || amount > MAX_AMOUNT) return -1;
    best[0] = 0;
    for (int a = 1; a <= amount; ++a) {
        best[a] = INF;
        for (int i = 0; i < count; ++i) {
            if (coins[i] <= a && best[a - coins[i]] + 1 < best[a]) best[a] = best[a - coins[i]] + 1;
        }
    }
    return best[amount] >= INF ? -1 : best[amount];
}

/* 순서를 구분하지 않고 amount를 만드는 동전 조합의 수 */
static long long count_ways(const int coins[], int count, int amount)
{
    long long ways[MAX_AMOUNT + 1] = {1};
    if (amount < 0 || amount > MAX_AMOUNT) return 0;
    for (int i = 0; i < count; ++i) {
        for (int a = coins[i]; a <= amount; ++a) ways[a] += ways[a - coins[i]];
    }
    return ways[amount];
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
