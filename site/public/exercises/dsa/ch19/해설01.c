#include <stdio.h>
#include <string.h>

enum { MAX = 8 };

/* 0 북, 1 동, 2 남, 3 서: 시계 방향 순서 */
static const int dr[4] = {-1, 0, 1, 0};
static const int dc[4] = {0, 1, 0, -1};
static const char dir_name[4] = {'N', 'E', 'S', 'W'};

typedef struct {
    char cell[MAX][MAX + 1]; /* '#' 벽, '.' 먼지, '*' 청소한 칸 */
    int rows, cols;
    int r, c, d;     /* 로봇의 행, 열, 방향 */
    int cleaned;     /* 청소한 칸 수 */
} Room;

/* 한 단계: 앞 칸이 격자 안이고 먼지('.')면 그 칸으로 가서 청소하고 1을 돌려준다.
   아니면 제자리에서 시계 방향으로 돌고 0을 돌려준다. */
static int step(Room *room)
{
    int nr = room->r + dr[room->d], nc = room->c + dc[room->d];
    if (nr >= 0 && nr < room->rows && nc >= 0 && nc < room->cols && room->cell[nr][nc] == '.') {
        room->r = nr;
        room->c = nc;
        room->cell[nr][nc] = '*';
        ++room->cleaned;
        return 1;
    }
    room->d = (room->d + 1) % 4;
    return 0;
}

/* 시작 칸을 청소한 뒤 step을 되풀이한다. 네 번 연속 돌기만 했거나
   max_steps 단계를 썼으면 멈추고, 쓴 단계 수를 돌려준다. */
static int simulate(Room *room, int max_steps)
{
    int steps = 0, turns = 0;
    room->cell[room->r][room->c] = '*';
    room->cleaned = 1;
    while (steps < max_steps && turns < 4) {
        if (step(room)) turns = 0;
        else ++turns;
        ++steps;
    }
    return steps;
}

static void run(const char *label, const char *const map[], int rows, int r, int c, int d, int max_steps)
{
    Room room = {.rows = rows, .cols = (int)strlen(map[0]), .r = r, .c = c, .d = d};
    for (int i = 0; i < rows; ++i) strcpy(room.cell[i], map[i]);
    int steps = simulate(&room, max_steps);
    printf("%s: cleaned=%d steps=%d at (%d,%d) %c\n", label, room.cleaned, steps, room.r, room.c, dir_name[room.d]);
    for (int i = 0; i < rows; ++i) printf("  %s\n", room.cell[i]);
}

int main(void)
{
    const char *const small[] = {"...", ".#."};
    const char *const room[] = {"....", ".##.", "....", "#..."};
    run("small", small, 2, 0, 0, 1, 100);
    run("room", room, 4, 0, 0, 1, 100);
    run("room limit 5", room, 4, 0, 0, 1, 5);
    return 0;
}
