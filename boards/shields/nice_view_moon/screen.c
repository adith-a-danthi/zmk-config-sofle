#include <string.h>

#include <lvgl.h>
#include <zephyr/kernel.h>

#include <zephyr/logging/log.h>
LOG_MODULE_DECLARE(zmk, CONFIG_ZMK_LOG_LEVEL);

#include <zmk/battery.h>
#include <zmk/display.h>
#include <zmk/event_manager.h>
#include <zmk/events/battery_state_changed.h>

#include "moon.h"

#if MOON_LEFT
#include <zmk/ble.h>
#include <zmk/endpoints.h>
#include <zmk/events/ble_active_profile_changed.h>
#include <zmk/events/endpoint_changed.h>
#include <zmk/events/layer_state_changed.h>
#include <zmk/keymap.h>
#else
#include <zmk/events/split_peripheral_status_changed.h>
#include <zmk/split/bluetooth/peripheral.h>
#endif

#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
#include <zmk/events/usb_conn_state_changed.h>
#include <zmk/usb.h>
#endif

// The panel shows LVGL's black as a light pixel and its white as a dark one.
#if IS_ENABLED(CONFIG_NICE_VIEW_MOON_LIGHT)
#define LIT 0xff
#define UNLIT 0x00
#else
#define LIT 0x00
#define UNLIT 0xff
#endif

#define PALETTE_SIZE 8

static uint8_t image_data[PALETTE_SIZE + MOON_BUFFER_SIZE] = {
    UNLIT, UNLIT, UNLIT, 0xff, LIT, LIT, LIT, 0xff,
};

static const lv_img_dsc_t image_dsc = {
    .header.cf = LV_IMG_CF_INDEXED_1BIT,
    .header.w = MOON_PANEL_WIDTH,
    .header.h = MOON_PANEL_HEIGHT,
    .data_size = sizeof(image_data),
    .data = image_data,
};

static lv_obj_t *image;

static bool usb_powered(void) {
#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
    return zmk_usb_is_powered();
#else
    return false;
#endif
}

// Runs on the display queue. Only touches the panel when something visible changed.
static void update_screen(struct moon_state state) {
    static uint8_t next[MOON_BUFFER_SIZE];

    moon_draw(next, &state);
    if (memcmp(&image_data[PALETTE_SIZE], next, sizeof(next)) != 0) {
        memcpy(&image_data[PALETTE_SIZE], next, sizeof(next));
        lv_obj_invalidate(image);
    }
}

static struct moon_state get_state(const zmk_event_t *eh) {
    struct moon_state state = {
        .battery = MIN(zmk_battery_state_of_charge(), 100),
        .charging = usb_powered(),
    };

#if MOON_LEFT
    if (zmk_endpoints_selected().transport == ZMK_TRANSPORT_USB) {
        state.output = MOON_OUTPUT_USB;
    } else if (zmk_ble_active_profile_is_connected()) {
        state.output = MOON_OUTPUT_BLUETOOTH;
    } else {
        state.output = MOON_OUTPUT_DISCONNECTED;
    }
    state.profile = zmk_ble_active_profile_index();

    state.layer_index = zmk_keymap_highest_layer_active();
    state.layer_name = zmk_keymap_layer_name(zmk_keymap_layer_index_to_id(state.layer_index));
#if CONFIG_NICE_VIEW_MOON_WINDOWS_LAYER >= 0
    state.windows = zmk_keymap_layer_active(CONFIG_NICE_VIEW_MOON_WINDOWS_LAYER);
#endif
#else
    state.connected = zmk_split_bt_peripheral_is_connected();
#endif

    return state;
}

ZMK_DISPLAY_WIDGET_LISTENER(moon_screen, struct moon_state, update_screen, get_state)

ZMK_SUBSCRIPTION(moon_screen, zmk_battery_state_changed);
#if IS_ENABLED(CONFIG_USB_DEVICE_STACK)
ZMK_SUBSCRIPTION(moon_screen, zmk_usb_conn_state_changed);
#endif
#if MOON_LEFT
ZMK_SUBSCRIPTION(moon_screen, zmk_layer_state_changed);
ZMK_SUBSCRIPTION(moon_screen, zmk_endpoint_changed);
ZMK_SUBSCRIPTION(moon_screen, zmk_ble_active_profile_changed);
#else
ZMK_SUBSCRIPTION(moon_screen, zmk_split_peripheral_status_changed);
#endif

lv_obj_t *zmk_display_status_screen() {
    lv_obj_t *screen = lv_obj_create(NULL);

    image = lv_img_create(screen);
    lv_img_set_src(image, &image_dsc);
    lv_obj_align(image, LV_ALIGN_TOP_LEFT, 0, 0);

    moon_screen_init();

    return screen;
}
