/* The worker sends compact input-only JSON lines in this exact example format. */
#include <stdio.h>
#include <string.h>
static int asset_add(int a, int b) { return a + b; }
int main(void) {
    char line[1024], id[128];
    int a, b;
    while (fgets(line, sizeof(line), stdin)) {
        if (sscanf(line, "{\"id\":\"%127[^\"]\",\"input\":{\"a\":%d,\"b\":%d}}", id, &a, &b) != 3) return 2;
        printf("{\"id\":\"%s\",\"actual\":%d}\n", id, asset_add(a, b));
    }
    return 0;
}
