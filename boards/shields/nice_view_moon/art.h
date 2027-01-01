#pragma once

#include <stdint.h>

// The central half runs the left display, the peripheral half the right one.
#if !defined(CONFIG_ZMK_SPLIT) || defined(CONFIG_ZMK_SPLIT_ROLE_CENTRAL)
#define MOON_LEFT 1
#else
#define MOON_LEFT 0
#endif

struct bitmap {
    uint8_t width;
    uint8_t height;
    const uint8_t *data;
};

#if MOON_LEFT
extern const struct bitmap art_waves_left;
extern const struct bitmap art_logo_mac;
extern const struct bitmap art_logo_windows;
extern const struct bitmap art_tile_bluetooth;
extern const struct bitmap art_tile_usb;
extern const struct bitmap art_bluetooth_off;
#else
extern const struct bitmap art_waves_right;
extern const struct bitmap art_waves_right_dark;
extern const struct bitmap art_half_left;
extern const struct bitmap art_half_right;
extern const struct bitmap art_half_right_faded;
extern const struct bitmap art_cross;
#endif

extern const struct bitmap art_bolt;

// The characters in both fonts, in order.
extern const char art_characters[];
#if MOON_LEFT
extern const uint8_t art_font_medium[][9];
#else
extern const uint8_t art_font_large[][12];
#endif
extern const uint8_t art_font_small[][7];
