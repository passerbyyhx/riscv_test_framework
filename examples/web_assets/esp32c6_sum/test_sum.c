/* No app_main: the console generates transport glue and input-only vectors. */
#include <stdint.h>
#include <stdio.h>
#include "cJSON.h"
#include "asset_adapter.h"
extern int asset_add(int a, int b);
int asset_evaluate(const char *case_id, const char *input_json, char *actual_json, size_t capacity) {
    (void)case_id;
    cJSON *input = cJSON_Parse(input_json);
    if (!input) return 1;
    cJSON *a = cJSON_GetObjectItemCaseSensitive(input, "a");
    cJSON *b = cJSON_GetObjectItemCaseSensitive(input, "b");
    if (!cJSON_IsNumber(a) || !cJSON_IsNumber(b)) { cJSON_Delete(input); return 2; }
    int result = asset_add(a->valueint, b->valueint);
    int written = snprintf(actual_json, capacity, "%d", result);
    cJSON_Delete(input);
    return written < 0 || (size_t)written >= capacity ? 3 : 0;
}
