#include "lcd_progress.h"

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/ledc.h"
#include "driver/spi_master.h"
#include "esp_attr.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_lcd_panel_vendor.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

enum {
    LCD_WIDTH = 172, LCD_HEIGHT = 320, STRIP_ROWS = 12,
    SAMPLING_ROW = 175, SAMPLING_HEIGHT = 7,
    LCD_MOSI = 6, LCD_SCLK = 7, LCD_CS = 14, LCD_DC = 15,
    LCD_RST = 21, LCD_BL = 22, TF_CS = 4,
    BACKLIGHT_DUTY = 96, /* 37.5% at eight-bit resolution. */
};

#define RGB565(r, g, b) ((uint16_t)((((r) & 0xf8) << 8) | (((g) & 0xfc) << 3) | ((b) >> 3)))

static const uint16_t background = RGB565(9, 17, 30);
static const uint16_t track = RGB565(35, 55, 76);
static const uint16_t foreground = RGB565(227, 237, 249);
static const uint16_t muted = RGB565(133, 165, 193);
static const uint16_t cyan = RGB565(45, 199, 224);
static const uint16_t amber = RGB565(247, 183, 65);
static const uint16_t green = RGB565(57, 214, 129);
static const uint16_t red = RGB565(247, 90, 100);

/* Five columns by seven rows. The screen uses only these uppercase glyphs. */
static const uint8_t font['Z' - ' ' + 1][7] = {
    ['-' - ' '] = {0, 0, 0, 31, 0, 0, 0},
    ['/' - ' '] = {1, 2, 2, 4, 8, 8, 16},
    [':' - ' '] = {0, 4, 4, 0, 4, 4, 0},
    ['0' - ' '] = {14, 17, 19, 21, 25, 17, 14},
    ['1' - ' '] = {4, 12, 4, 4, 4, 4, 14},
    ['2' - ' '] = {14, 17, 1, 2, 4, 8, 31},
    ['3' - ' '] = {30, 1, 1, 14, 1, 1, 30},
    ['4' - ' '] = {2, 6, 10, 18, 31, 2, 2},
    ['5' - ' '] = {31, 16, 16, 30, 1, 1, 30},
    ['6' - ' '] = {14, 16, 16, 30, 17, 17, 14},
    ['7' - ' '] = {31, 1, 2, 4, 8, 8, 8},
    ['8' - ' '] = {14, 17, 17, 14, 17, 17, 14},
    ['9' - ' '] = {14, 17, 17, 15, 1, 1, 14},
    ['A' - ' '] = {14, 17, 17, 31, 17, 17, 17},
    ['B' - ' '] = {30, 17, 17, 30, 17, 17, 30},
    ['C' - ' '] = {14, 17, 16, 16, 16, 17, 14},
    ['D' - ' '] = {30, 17, 17, 17, 17, 17, 30},
    ['E' - ' '] = {31, 16, 16, 30, 16, 16, 31},
    ['F' - ' '] = {31, 16, 16, 30, 16, 16, 16},
    ['G' - ' '] = {14, 17, 16, 23, 17, 17, 15},
    ['H' - ' '] = {17, 17, 17, 31, 17, 17, 17},
    ['I' - ' '] = {14, 4, 4, 4, 4, 4, 14},
    ['J' - ' '] = {7, 2, 2, 2, 2, 18, 12},
    ['K' - ' '] = {17, 18, 20, 24, 20, 18, 17},
    ['L' - ' '] = {16, 16, 16, 16, 16, 16, 31},
    ['M' - ' '] = {17, 27, 21, 21, 17, 17, 17},
    ['N' - ' '] = {17, 25, 21, 19, 17, 17, 17},
    ['O' - ' '] = {14, 17, 17, 17, 17, 17, 14},
    ['P' - ' '] = {30, 17, 17, 30, 16, 16, 16},
    ['Q' - ' '] = {14, 17, 17, 17, 21, 18, 13},
    ['R' - ' '] = {30, 17, 17, 30, 20, 18, 17},
    ['S' - ' '] = {15, 16, 16, 14, 1, 1, 30},
    ['T' - ' '] = {31, 4, 4, 4, 4, 4, 4},
    ['U' - ' '] = {17, 17, 17, 17, 17, 17, 14},
    ['V' - ' '] = {17, 17, 17, 17, 17, 10, 4},
    ['W' - ' '] = {17, 17, 17, 21, 21, 21, 10},
    ['X' - ' '] = {17, 17, 10, 4, 10, 17, 17},
    ['Y' - ' '] = {17, 17, 10, 4, 4, 4, 4},
    ['Z' - ' '] = {31, 1, 2, 4, 8, 16, 31},
};

typedef struct {
    const char *status;
    uint16_t accent;
    unsigned fill;
    char operation[16];
    char groups[36];
    char sampling[32];
    char cases[24];
    char passes[20];
    char failures[20];
} screen_t;

static DMA_ATTR uint8_t pixels[LCD_WIDTH * STRIP_ROWS * 2];
static const char *tag = "act4_lcd";
static esp_lcd_panel_handle_t panel;
static SemaphoreHandle_t transfer_done;
static bool started;
static bool display_available;
static bool backlight_ready;

static bool color_transferred(esp_lcd_panel_io_handle_t io,
                              esp_lcd_panel_io_event_data_t *event, void *context)
{
    (void)io;
    (void)event;
    BaseType_t wake = pdFALSE;
    xSemaphoreGiveFromISR((SemaphoreHandle_t)context, &wake);
    return wake == pdTRUE;
}

static void disable_display(const char *step, esp_err_t error)
{
    display_available = false;
    if (backlight_ready && ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, 0) == ESP_OK) {
        (void)ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    }
    ESP_LOGW(tag, "%s failed (%s). Continuing with USB serial results.", step, esp_err_to_name(error));
}

typedef struct { int y; int height; } strip_t;

static void rectangle(strip_t strip, int x, int y, int width, int height, uint16_t color)
{
    const int end_x = x + width < LCD_WIDTH ? x + width : LCD_WIDTH;
    const int end_y = y + height < strip.y + strip.height ? y + height : strip.y + strip.height;
    const int start_x = x > 0 ? x : 0;
    const int start_y = y > strip.y ? y : strip.y;
    if (start_x >= end_x || start_y >= end_y) {
        return;
    }
    for (int row = start_y; row < end_y; ++row) {
        uint8_t *pixel = pixels + 2 * ((row - strip.y) * LCD_WIDTH + start_x);
        for (int col = start_x; col < end_x; ++col) {
            *pixel++ = (uint8_t)color;
            *pixel++ = (uint8_t)(color >> 8);
        }
    }
}

static void text(strip_t strip, int x, int y, unsigned scale, uint16_t color, const char *value)
{
    if (y >= strip.y + strip.height || y + (int)(7 * scale) <= strip.y) {
        return;
    }
    for (; *value != '\0' && x < LCD_WIDTH; ++value, x += 6 * (int)scale) {
        const unsigned char glyph = (unsigned char)*value;
        if (glyph < ' ' || glyph > 'Z') {
            continue;
        }
        for (int row = 0; row < 7; ++row) {
            const uint8_t bits = font[glyph - ' '][row];
            for (int col = 0; col < 5; ++col) {
                if (bits & (1u << (4 - col))) {
                    rectangle(strip, x + col * (int)scale, y + row * (int)scale,
                              (int)scale, (int)scale, color);
                }
            }
        }
    }
}

static void draw_strip(strip_t strip, const screen_t *screen)
{
    rectangle(strip, 0, strip.y, LCD_WIDTH, strip.height, background);
    rectangle(strip, 0, 0, LCD_WIDTH, 5, cyan);
    text(strip, 12, 23, 2, foreground, "ACT4 REPLAY");
    text(strip, 12, 49, 1, muted, "WAVESHARE C6");
    rectangle(strip, 12, 68, 148, 1, track);

    const int status_width = (6 * (int)strlen(screen->status) - 1) * 3;
    text(strip, (LCD_WIDTH - status_width) / 2, 83, 3, screen->accent, screen->status);
    text(strip, 12, 118, 2, foreground, screen->operation);
    text(strip, 12, 153, 2, foreground, screen->groups);
    text(strip, 12, SAMPLING_ROW, 1, amber, screen->sampling);
    text(strip, 12, 188, 1, muted, "HOST VERIFIED CASES");
    text(strip, 12, 204, 2, foreground, screen->cases);
    rectangle(strip, 12, 235, 148, 14, track);
    rectangle(strip, 12, 235, (int)screen->fill, 14, screen->accent);
    text(strip, 12, 268, 2, green, screen->passes);
    text(strip, 12, 291, 2, red, screen->failures);
}

static void draw_screen(const screen_t *screen, int first_row, int last_row)
{
    const TickType_t started_at = xTaskGetTickCount();
    const TickType_t frame_timeout = pdMS_TO_TICKS(350) + 1;
    const TickType_t transfer_timeout = pdMS_TO_TICKS(40) + 1;
    for (int y = first_row; y < last_row; y += STRIP_ROWS) {
        if (xTaskGetTickCount() - started_at >= frame_timeout) {
            disable_display("LCD frame", ESP_ERR_TIMEOUT);
            return;
        }
        const int height = last_row - y < STRIP_ROWS ? last_row - y : STRIP_ROWS;
        draw_strip((strip_t){y, height}, screen);
        (void)xSemaphoreTake(transfer_done, 0);
        esp_err_t error = esp_lcd_panel_draw_bitmap(panel, 0, y, LCD_WIDTH, y + height, pixels);
        if (error != ESP_OK) {
            disable_display("draw bitmap", error);
            return;
        }
        const TickType_t elapsed = xTaskGetTickCount() - started_at;
        const TickType_t remaining = elapsed < frame_timeout ? frame_timeout - elapsed : 0;
        if (remaining == 0 ||
            xSemaphoreTake(transfer_done, remaining < transfer_timeout ? remaining : transfer_timeout) != pdTRUE) {
            /* The DMA buffer is static and is never touched again after a timeout. */
            disable_display("LCD DMA transfer", ESP_ERR_TIMEOUT);
            return;
        }
    }
}

static void refresh(const char *status, const char *operation,
                    unsigned groups_done, unsigned groups_total,
                    unsigned passed, unsigned failed, unsigned cases_total, int first_row)
{
    if (!display_available) {
        return;
    }
    if (status == NULL || *status == '\0' || strlen(status) > 9) {
        status = "ERROR";
    }
    screen_t screen = {.status = status, .accent = cyan};
    if (strcmp(status, "PASS") == 0) {
        screen.accent = green;
    } else if (strcmp(status, "FAIL") == 0 || strcmp(status, "ERROR") == 0) {
        screen.accent = red;
    } else if (strcmp(status, "VERIFYING") == 0) {
        screen.accent = amber;
    }
    const uint64_t done = (uint64_t)passed + failed;
    const unsigned verified = done <= cases_total ? (unsigned)done : cases_total;
    screen.fill = cases_total ? (unsigned)(UINT64_C(148) * verified / cases_total) : 0;
    snprintf(screen.operation, sizeof(screen.operation), "OP: %.5s", operation && *operation ? operation : "--");
    snprintf(screen.groups, sizeof(screen.groups), "GROUPS %u/%u", groups_done, groups_total);
    snprintf(screen.cases, sizeof(screen.cases), "%u/%u", verified, cases_total);
    snprintf(screen.passes, sizeof(screen.passes), "PASS %u", passed);
    snprintf(screen.failures, sizeof(screen.failures), "FAIL %u", failed);
    draw_screen(&screen, first_row, LCD_HEIGHT);
}

static esp_err_t configure_glass(esp_lcd_panel_io_handle_t io)
{
    // Board-specific power and gamma settings from Waveshare's ESP-IDF demo.
    static const struct {
        uint8_t command;
        uint8_t length;
        uint8_t data[14];
    } commands[] = {
        {0xb0, 2, {0x00, 0xe8}}, /* RAMCTRL: little-endian RGB565 input. */
        {0xb2, 5, {0x0c, 0x0c, 0x00, 0x33, 0x33}},
        {0xb7, 1, {0x75}},
        {0xbb, 1, {0x1a}},
        {0xc0, 1, {0x80}},
        {0xc2, 2, {0x01, 0xff}},
        {0xc3, 1, {0x13}},
        {0xc4, 1, {0x20}},
        {0xc6, 1, {0x0f}},
        {0xd0, 1, {0xa4}},
        {0xe0, 14, {0xd0, 0x0d, 0x14, 0x0d, 0x0d, 0x09, 0x38, 0x44, 0x4e, 0x3a, 0x17, 0x18, 0x2f, 0x30}},
        {0xe1, 14, {0xd0, 0x09, 0x0f, 0x08, 0x07, 0x14, 0x37, 0x44, 0x4d, 0x38, 0x15, 0x16, 0x2c, 0x2e}},
    };
    for (unsigned i = 0; i < sizeof(commands) / sizeof(commands[0]); ++i) {
        const esp_err_t error = esp_lcd_panel_io_tx_param(io, commands[i].command, commands[i].data, commands[i].length);
        if (error != ESP_OK) {
            return error;
        }
    }
    return ESP_OK;
}

void lcd_progress_init(void)
{
    if (started) {
        return;
    }
    started = true;

    const ledc_timer_config_t timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE, .timer_num = LEDC_TIMER_0,
        .duty_resolution = LEDC_TIMER_8_BIT, .freq_hz = 5000, .clk_cfg = LEDC_AUTO_CLK,
    };
    const ledc_channel_config_t backlight = {
        .gpio_num = LCD_BL, .speed_mode = LEDC_LOW_SPEED_MODE, .channel = LEDC_CHANNEL_0,
        .intr_type = LEDC_INTR_DISABLE, .timer_sel = LEDC_TIMER_0, .duty = 0, .hpoint = 0,
    };
    const spi_bus_config_t bus = {
        .mosi_io_num = LCD_MOSI, .miso_io_num = -1, .sclk_io_num = LCD_SCLK,
        .quadwp_io_num = -1, .quadhd_io_num = -1,
        .data4_io_num = -1, .data5_io_num = -1, .data6_io_num = -1, .data7_io_num = -1,
        .max_transfer_sz = sizeof(pixels),
    };
    const esp_lcd_panel_io_spi_config_t io_config = {
        .cs_gpio_num = LCD_CS, .dc_gpio_num = LCD_DC, .spi_mode = 0,
        .pclk_hz = 12 * 1000 * 1000, .trans_queue_depth = 1, .lcd_cmd_bits = 8, .lcd_param_bits = 8,
    };
    const esp_lcd_panel_dev_config_t panel_config = {
        .reset_gpio_num = LCD_RST, .rgb_ele_order = LCD_RGB_ELEMENT_ORDER_BGR,
        .data_endian = LCD_RGB_DATA_ENDIAN_LITTLE, .bits_per_pixel = 16,
    };
    const esp_lcd_panel_io_callbacks_t callbacks = {.on_color_trans_done = color_transferred};
    esp_lcd_panel_io_handle_t io;

#define TRY_LCD(expression) do {                         \
        esp_err_t error = (expression);                   \
        if (error != ESP_OK) {                            \
            disable_display(#expression, error);         \
            return;                                      \
        }                                                \
    } while (0)

    transfer_done = xSemaphoreCreateBinary();
    if (!transfer_done) {
        disable_display("allocate LCD transfer semaphore", ESP_ERR_NO_MEM);
        return;
    }
    TRY_LCD(ledc_timer_config(&timer));
    TRY_LCD(ledc_channel_config(&backlight));
    backlight_ready = true;
    TRY_LCD(gpio_set_level(TF_CS, 1));
    TRY_LCD(gpio_set_direction(TF_CS, GPIO_MODE_OUTPUT));
    TRY_LCD(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
    TRY_LCD(esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)(intptr_t)SPI2_HOST, &io_config, &io));
    TRY_LCD(esp_lcd_panel_io_register_event_callbacks(io, &callbacks, transfer_done));
    TRY_LCD(esp_lcd_new_panel_st7789(io, &panel_config, &panel));
    TRY_LCD(esp_lcd_panel_reset(panel));
    TRY_LCD(esp_lcd_panel_init(panel));
    TRY_LCD(configure_glass(io));
    TRY_LCD(esp_lcd_panel_invert_color(panel, true));
    /* The 172-column glass is centered in the controller's 240-column RAM. */
    TRY_LCD(esp_lcd_panel_set_gap(panel, 34, 0));
    TRY_LCD(esp_lcd_panel_mirror(panel, true, false));
    TRY_LCD(esp_lcd_panel_disp_on_off(panel, true));

    display_available = true;
    refresh("READY", NULL, 0, 0, 0, 0, 0, 0);
    if (display_available) {
        TRY_LCD(ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, BACKLIGHT_DUTY));
        TRY_LCD(ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0));
    }
#undef TRY_LCD
}

void lcd_progress_update(const char *status, const char *operation,
                         unsigned groups_done, unsigned groups_total,
                         unsigned passed, unsigned failed, unsigned cases_total)
{
    refresh(status, operation, groups_done, groups_total, passed, failed, cases_total, 72);
}

void lcd_progress_sampling(unsigned completed, unsigned total)
{
    if (!display_available) {
        return;
    }
    /* Refresh just the sampling row. Host-verified counts stay visible. */
    screen_t screen = {.status = ""};
    snprintf(screen.sampling, sizeof(screen.sampling), "SAMPLES %u/%u", completed, total);
    draw_screen(&screen, SAMPLING_ROW, SAMPLING_ROW + SAMPLING_HEIGHT);
}
