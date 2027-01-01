#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "art.h"

// The panel is landscape, but it's mounted on its side and read in portrait.
#define MOON_PANEL_WIDTH 160
#define MOON_PANEL_HEIGHT 68
#define MOON_BUFFER_SIZE (MOON_PANEL_WIDTH / 8 * MOON_PANEL_HEIGHT)

#if MOON_LEFT

enum moon_output { MOON_OUTPUT_BLUETOOTH, MOON_OUTPUT_DISCONNECTED, MOON_OUTPUT_USB };

struct moon_state {
    uint8_t battery;
    bool charging;
    enum moon_output output;
    uint8_t profile;
    uint8_t layer_index;
    const char *layer_name;
    bool windows;
};

#else

struct moon_state {
    uint8_t battery;
    bool charging;
    bool connected;
};

#endif

// Draws the whole screen, one bit per pixel, where a set bit is a lit pixel.
void moon_draw(uint8_t buffer[MOON_BUFFER_SIZE], const struct moon_state *state);
