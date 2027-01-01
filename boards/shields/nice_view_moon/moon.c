#include <stdio.h>
#include <string.h>

#include "moon.h"

#define WIDTH MOON_PANEL_HEIGHT
#define HEIGHT MOON_PANEL_WIDTH

#define MOON_X 34
#define MOON_Y 51

#define SMALL_ADVANCE 6

// Portrait coordinates, with the top of the screen on the right edge of the panel.
static void set_pixel(uint8_t *buffer, int x, int y, bool lit) {
    if (x < 0 || x >= WIDTH || y < 0 || y >= HEIGHT) {
        return;
    }

    int column = HEIGHT - 1 - y;
    uint8_t *byte = &buffer[x * (MOON_PANEL_WIDTH / 8) + column / 8];
    uint8_t mask = 0x80 >> (column % 8);

    *byte = lit ? *byte | mask : *byte & ~mask;
}

static void fill_rect(uint8_t *buffer, int x, int y, int width, int height) {
    for (int row = 0; row < height; row++) {
        for (int column = 0; column < width; column++) {
            set_pixel(buffer, x + column, y + row, true);
        }
    }
}

static void draw_bits(uint8_t *buffer, int x, int y, int width, int height, const uint8_t *data,
                      bool lit) {
    int stride = (width + 7) / 8;

    for (int row = 0; row < height; row++) {
        for (int column = 0; column < width; column++) {
            if (data[row * stride + column / 8] & (0x80 >> (column % 8))) {
                set_pixel(buffer, x + column, y + row, lit);
            }
        }
    }
}

static void draw_bitmap(uint8_t *buffer, int x, int y, const struct bitmap *bitmap, bool lit) {
    draw_bits(buffer, x, y, bitmap->width, bitmap->height, bitmap->data, lit);
}

// Unknown characters are left blank.
static int glyph_index(char c) {
    if (c >= 'a' && c <= 'z') {
        c -= 'a' - 'A';
    }

    const char *found = c == '\0' ? NULL : strchr(art_characters, c);
    return found == NULL ? 0 : found - art_characters;
}

static void draw_small(uint8_t *buffer, int x, int y, const char *text, bool lit) {
    for (; *text != '\0'; text++, x += SMALL_ADVANCE) {
        draw_bits(buffer, x, y, 5, 7, art_font_small[glyph_index(*text)], lit);
    }
}

#if MOON_LEFT

#define MEDIUM_ADVANCE 7
#define MEDIUM_BOLD_ADVANCE 8
#define MEDIUM_MAX_CHARACTERS 8
#define SMALL_MAX_CHARACTERS 11
#define PROFILE_COUNT 5

static void draw_medium(uint8_t *buffer, int x, int y, const char *text, bool bold) {
    for (; *text != '\0'; text++, x += bold ? MEDIUM_BOLD_ADVANCE : MEDIUM_ADVANCE) {
        const uint8_t *glyph = art_font_medium[glyph_index(*text)];
        draw_bits(buffer, x - 1, y, 7, 9, glyph, true);
        if (bold) {
            draw_bits(buffer, x, y, 7, 9, glyph, true);
        }
    }
}

static void outline_rect(uint8_t *buffer, int x, int y, int width, int height) {
    fill_rect(buffer, x, y, width, 1);
    fill_rect(buffer, x, y + height - 1, width, 1);
    fill_rect(buffer, x, y, 1, height);
    fill_rect(buffer, x + width - 1, y, 1, height);
}

static void draw_output(uint8_t *buffer, const struct moon_state *state) {
    switch (state->output) {
    case MOON_OUTPUT_USB:
        draw_bitmap(buffer, 3, 3, &art_tile_usb, true);
        break;
    case MOON_OUTPUT_BLUETOOTH:
        draw_bitmap(buffer, 3, 3, &art_tile_bluetooth, true);
        break;
    case MOON_OUTPUT_DISCONNECTED:
        draw_bitmap(buffer, 3, 3, &art_bluetooth_off, true);
        break;
    }
}

static void draw_battery(uint8_t *buffer, const struct moon_state *state) {
    fill_rect(buffer, 63, 7, 1, 5);
    if (state->charging) {
        fill_rect(buffer, 46, 4, 17, 11);
        draw_bitmap(buffer, 52, 5, &art_bolt, false);
    } else {
        outline_rect(buffer, 46, 4, 17, 11);
        fill_rect(buffer, 48, 6, 1 + (state->battery * 12 + 50) / 100, 7);
    }

    // There's no room for the percent sign at 100.
    char text[6];
    snprintf(text, sizeof(text), state->battery < 100 ? "%u%%" : "%u", state->battery);
    draw_medium(buffer, 44 - (int)strlen(text) * MEDIUM_ADVANCE, 5, text, false);
}

static void draw_layer(uint8_t *buffer, const struct moon_state *state) {
    char text[SMALL_MAX_CHARACTERS + 1];
    if (state->layer_name == NULL || state->layer_name[0] == '\0') {
        snprintf(text, sizeof(text), "Layer %u", state->layer_index);
    } else {
        snprintf(text, sizeof(text), "%s", state->layer_name);
    }

    int length = strlen(text);
    if (length <= MEDIUM_MAX_CHARACTERS) {
        draw_medium(buffer, (WIDTH - (length * MEDIUM_BOLD_ADVANCE - 1)) / 2, 137, text, true);
    } else {
        draw_small(buffer, (WIDTH - (length * SMALL_ADVANCE - 1)) / 2, 138, text, true);
    }
}

static void draw_profiles(uint8_t *buffer, const struct moon_state *state) {
    for (int i = 0; i < PROFILE_COUNT; i++) {
        bool active = i == state->profile;
        fill_rect(buffer, 11 + i * 10, active ? 151 : 152, 6, active ? 3 : 1);
    }
}

void moon_draw(uint8_t buffer[MOON_BUFFER_SIZE], const struct moon_state *state) {
    memset(buffer, 0, MOON_BUFFER_SIZE);
    draw_bitmap(buffer, 0, 0, &art_waves_left, true);

    if (state->windows) {
        draw_bitmap(buffer, MOON_X - 8, MOON_Y - 8, &art_logo_windows, false);
    } else {
        draw_bitmap(buffer, MOON_X - art_logo_mac.width / 2, MOON_Y - 12, &art_logo_mac, false);
    }

    draw_output(buffer, state);
    draw_battery(buffer, state);
    draw_layer(buffer, state);
    draw_profiles(buffer, state);
}

#else

#define LARGE_ADVANCE 10

static void draw_large(uint8_t *buffer, int x, int y, const char *text, bool lit) {
    for (; *text != '\0'; text++, x += LARGE_ADVANCE) {
        draw_bits(buffer, x, y, 8, 12, art_font_large[glyph_index(*text)], lit);
    }
}

static void draw_link(uint8_t *buffer, const struct moon_state *state) {
    int center = state->charging ? 26 : 34;

    if (state->connected) {
        draw_bitmap(buffer, center - 14, 4, &art_half_left, true);
        draw_bitmap(buffer, center + 3, 4, &art_half_right, true);
        fill_rect(buffer, center - 2, 8, 4, 1);
    } else {
        draw_bitmap(buffer, center - 17, 4, &art_half_left, true);
        draw_bitmap(buffer, center + 6, 4, &art_half_right_faded, true);
        draw_bitmap(buffer, center - 3, 6, &art_cross, true);
    }

    if (state->charging) {
        draw_bitmap(buffer, 50, 5, &art_bolt, true);
    }
}

void moon_draw(uint8_t buffer[MOON_BUFFER_SIZE], const struct moon_state *state) {
    // The moon goes dark when the battery is low.
    bool dark = state->battery <= CONFIG_NICE_VIEW_MOON_LOW_BATTERY && !state->charging;

    memset(buffer, 0, MOON_BUFFER_SIZE);
    draw_bitmap(buffer, 0, 0, dark ? &art_waves_right_dark : &art_waves_right, true);
    draw_link(buffer, state);

    char text[4];
    snprintf(text, sizeof(text), "%u", state->battery);

    // There's no room for the percent sign at 100.
    int length = strlen(text);
    bool percent = length < 3;
    int x = MOON_X - (length * LARGE_ADVANCE - 2) / 2 - (percent ? 4 : 0);

    draw_large(buffer, x, MOON_Y - 6, text, dark);
    if (percent) {
        draw_small(buffer, x + length * LARGE_ADVANCE, MOON_Y - 1, "%", dark);
    }
}

#endif
