// ds4: PS4 (DualShock 4) controller for MicroPython on the ESP32, using Bluepad32 + BTstack (Bluetooth Classic).
//
// The whole path from the controller to Python is this one file:
//   Bluetooth task (core 0, Bluepad32)  --on_controller_data-->  one struct  <--ds4.read()--  Python (core 1)
// Python polls ds4.read() and moves the servos itself. Nothing is queued: read() always returns the LATEST report,
// so a slow Python loop can never act on old stick positions.
//
// Python API (all calls are cheap and never block):
//   ds4.start()                 start Bluetooth once (later calls do nothing)
//   ds4.read()                  None when no controller, else a tuple:
//                               (seq, buttons, dpad, misc, lx, ly, rx, ry, l2, r2, battery)
//                               seq +1 per report (Python sees a frozen link), sticks -512..511 (up = negative),
//                               l2/r2 0..1023, battery 0 = unknown, 1..255 = empty..full
//   ds4.color(r, g, b)          light bar colour (0..255 each), sent with the next report
//   ds4.rumble(ms, strength)    rumble for ms (0..1000), strength 0..255, sent with the next report
//   ds4.pairing(on)             True: a NEW controller in pairing mode (SHARE + PS) may connect.
//                               False: only controllers paired before can reconnect (press PS).
//   ds4.forget()                forget all paired controllers (and disconnect the current one)
//   ds4.drop()                  disconnect the current controller
//   ds4.info()                  (bt_running, connected, pairing_open, name, reports)
#include <string.h>

#include "py/runtime.h"
#include "py/obj.h"

#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/idf_additions.h"
#include "nvs.h"

#include <btstack_port_esp32.h>
#include <btstack_run_loop.h>
#include <uni.h>

typedef struct {
    bool connected;
    uint32_t seq;
    uint16_t buttons;
    uint8_t dpad, misc, battery;
    int16_t lx, ly, rx, ry, l2, r2;
    char name[24];
} pad_state_t;

static portMUX_TYPE lock = portMUX_INITIALIZER_UNLOCKED;
static pad_state_t st;                       // written by the BT task, read by Python, always under 'lock'
static volatile bool running, pairing_open = true;
// requests from Python, carried out by the BT task (Bluepad32 must only be called from its own task)
static volatile bool want_color, want_rumble, want_forget, want_drop, want_pairing_change;
static volatile uint8_t col_r, col_g, col_b, rum_strength;
static volatile uint16_t rum_ms;
static uni_hid_device_t *dev;                // BT task only

// ---------------- Bluetooth task side (Bluepad32 "custom platform") ----------------
static void do_requests(void) {
    if (want_pairing_change) {
        want_pairing_change = false;
        if (pairing_open) {
            uni_bt_start_scanning_and_autoconnect_unsafe();
        } else {
            uni_bt_stop_scanning_unsafe();
        }
    }
    if (want_forget) {
        want_forget = false;
        if (dev) {
            uni_hid_device_disconnect(dev);
        }
        uni_bt_del_keys_unsafe();
    }
    if (want_drop) {
        want_drop = false;
        if (dev) {
            uni_hid_device_disconnect(dev);
        }
    }
    if (!dev) {
        return;
    }
    if (want_color) {
        want_color = false;
        if (dev->report_parser.set_lightbar_color) {
            dev->report_parser.set_lightbar_color(dev, col_r, col_g, col_b);
        }
    }
    if (want_rumble) {
        want_rumble = false;
        if (dev->report_parser.play_dual_rumble) {
            dev->report_parser.play_dual_rumble(dev, 0, rum_ms, rum_strength, rum_strength);
        }
    }
}

static void p_init(int argc, const char **argv) {
    (void)argc;
    (void)argv;
}

static void p_init_complete(void) {
    uni_bt_allow_incoming_connections(true);         // paired controllers reconnect by themselves (press PS)
    if (pairing_open) {
        uni_bt_start_scanning_and_autoconnect_unsafe();
    }
    running = true;
}

static uni_error_t p_discovered(bd_addr_t addr, const char *name, uint16_t cod, uint8_t rssi) {
    (void)addr;
    (void)name;
    (void)rssi;
    if (!pairing_open) {
        return UNI_ERROR_IGNORE_DEVICE;              // new controllers only while pairing is open
    }
    if ((cod & UNI_BT_COD_MAJOR_MASK) != UNI_BT_COD_MAJOR_PERIPHERAL) {
        return UNI_ERROR_IGNORE_DEVICE;
    }
    uint16_t minor = cod & UNI_BT_COD_MINOR_MASK;
    if ((minor & UNI_BT_COD_MINOR_KEYBOARD) == UNI_BT_COD_MINOR_KEYBOARD
        || (minor & UNI_BT_COD_MINOR_MICE) == UNI_BT_COD_MINOR_MICE) {
        return UNI_ERROR_IGNORE_DEVICE;              // gamepads only
    }
    return UNI_ERROR_SUCCESS;
}

static void p_connected(uni_hid_device_t *d) {
    (void)d;
}

static void p_disconnected(uni_hid_device_t *d) {
    if (d != dev) {
        return;
    }
    dev = NULL;
    portENTER_CRITICAL(&lock);
    st.connected = false;
    portEXIT_CRITICAL(&lock);
}

static uni_error_t p_ready(uni_hid_device_t *d) {
    if (dev && dev != d) {
        return UNI_ERROR_NO_SLOTS;                   // one controller at a time
    }
    dev = d;
    portENTER_CRITICAL(&lock);
    memset(&st, 0, sizeof(st));
    st.connected = true;
    strncpy(st.name, d->name, sizeof(st.name) - 1);
    portEXIT_CRITICAL(&lock);
    return UNI_ERROR_SUCCESS;
}

static void p_data(uni_hid_device_t *d, uni_controller_t *ctl) {
    if (d != dev || ctl->klass != UNI_CONTROLLER_CLASS_GAMEPAD) {
        return;
    }
    const uni_gamepad_t *g = &ctl->gamepad;
    portENTER_CRITICAL(&lock);
    st.seq++;
    st.buttons = g->buttons;
    st.dpad = g->dpad;
    st.misc = g->misc_buttons;
    st.lx = g->axis_x;
    st.ly = g->axis_y;
    st.rx = g->axis_rx;
    st.ry = g->axis_ry;
    st.l2 = g->brake;
    st.r2 = g->throttle;
    st.battery = ctl->battery;
    portEXIT_CRITICAL(&lock);
    do_requests();
}

static const uni_property_t *p_property(uni_property_idx_t idx) {
    (void)idx;
    return NULL;
}

static void p_oob(uni_platform_oob_event_t event, void *data) {
    (void)event;
    (void)data;
}

static struct uni_platform platform = {
    .name = "servo-tester",
    .init = p_init,
    .on_init_complete = p_init_complete,
    .on_device_discovered = p_discovered,
    .on_device_connected = p_connected,
    .on_device_disconnected = p_disconnected,
    .on_device_ready = p_ready,
    .on_oob_event = p_oob,
    .on_controller_data = p_data,
    .get_property = p_property,
};

// requests also have to work while no reports arrive (no controller): a slow BTstack timer picks them up
static btstack_timer_source_t poll_timer;
static void poll(btstack_timer_source_t *t) {
    do_requests();
    btstack_run_loop_set_timer(t, 100);
    btstack_run_loop_add_timer(t);
}

static void bt_task(void *arg) {
    (void)arg;
    btstack_init();
    uni_platform_set_custom(&platform);
    uni_init(0, NULL);
    btstack_run_loop_set_timer_handler(&poll_timer, poll);
    btstack_run_loop_set_timer(&poll_timer, 100);
    btstack_run_loop_add_timer(&poll_timer);
    btstack_run_loop_execute();                      // never returns
}

// ---------------- Python side ----------------
static bool started;

static mp_obj_t ds4_start(void) {
    if (!started) {
        started = true;
        // core 0: Wi-Fi and Bluetooth live there; MicroPython runs on core 1
        // stack size: NVS "servotester" / "btstackkb" (4..12 KB, default 8) - tunable without reflashing
        uint32_t stack = 8192;
        nvs_handle_t h;
        if (nvs_open("servotester", NVS_READONLY, &h) == ESP_OK) {
            int32_t v;
            if (nvs_get_i32(h, "btstackkb", &v) == ESP_OK && v >= 4 && v <= 12) {
                stack = (uint32_t)v * 1024;
            }
            nvs_close(h);
        }
        if (xTaskCreatePinnedToCore(bt_task, "ds4", stack, NULL, 5, NULL, 0) != pdPASS) {
            started = false;
            mp_raise_msg(&mp_type_OSError, MP_ERROR_TEXT("no memory for the Bluetooth task"));
        }
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(ds4_start_obj, ds4_start);

static mp_obj_t ds4_read(void) {
    pad_state_t s;
    portENTER_CRITICAL(&lock);
    s = st;
    portEXIT_CRITICAL(&lock);
    if (!s.connected) {
        return mp_const_none;
    }
    mp_obj_t t[11] = {
        mp_obj_new_int_from_uint(s.seq), MP_OBJ_NEW_SMALL_INT(s.buttons), MP_OBJ_NEW_SMALL_INT(s.dpad),
        MP_OBJ_NEW_SMALL_INT(s.misc), MP_OBJ_NEW_SMALL_INT(s.lx), MP_OBJ_NEW_SMALL_INT(s.ly),
        MP_OBJ_NEW_SMALL_INT(s.rx), MP_OBJ_NEW_SMALL_INT(s.ry), MP_OBJ_NEW_SMALL_INT(s.l2),
        MP_OBJ_NEW_SMALL_INT(s.r2), MP_OBJ_NEW_SMALL_INT(s.battery),
    };
    return mp_obj_new_tuple(11, t);
}
static MP_DEFINE_CONST_FUN_OBJ_0(ds4_read_obj, ds4_read);

static uint8_t byte_arg(mp_obj_t o) {
    mp_int_t v = mp_obj_get_int(o);
    return v < 0 ? 0 : v > 255 ? 255 : (uint8_t)v;
}

static mp_obj_t ds4_color(mp_obj_t r, mp_obj_t g, mp_obj_t b) {
    col_r = byte_arg(r);
    col_g = byte_arg(g);
    col_b = byte_arg(b);
    want_color = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_3(ds4_color_obj, ds4_color);

static mp_obj_t ds4_rumble(mp_obj_t ms, mp_obj_t strength) {
    mp_int_t m = mp_obj_get_int(ms);
    rum_ms = m < 0 ? 0 : m > 1000 ? 1000 : (uint16_t)m;
    rum_strength = byte_arg(strength);
    want_rumble = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_2(ds4_rumble_obj, ds4_rumble);

static mp_obj_t ds4_pairing(mp_obj_t on) {
    bool v = mp_obj_is_true(on);
    if (v != pairing_open) {
        pairing_open = v;
        want_pairing_change = true;
    }
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_1(ds4_pairing_obj, ds4_pairing);

static mp_obj_t ds4_forget(void) {
    want_forget = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(ds4_forget_obj, ds4_forget);

static mp_obj_t ds4_drop(void) {
    want_drop = true;
    return mp_const_none;
}
static MP_DEFINE_CONST_FUN_OBJ_0(ds4_drop_obj, ds4_drop);

static mp_obj_t ds4_info(void) {
    pad_state_t s;
    portENTER_CRITICAL(&lock);
    s = st;
    portEXIT_CRITICAL(&lock);
    mp_obj_t t[5] = {
        mp_obj_new_bool(running), mp_obj_new_bool(s.connected), mp_obj_new_bool(pairing_open),
        mp_obj_new_str(s.name, strlen(s.name)), mp_obj_new_int_from_uint(s.seq),
    };
    return mp_obj_new_tuple(5, t);
}
static MP_DEFINE_CONST_FUN_OBJ_0(ds4_info_obj, ds4_info);

static const mp_rom_map_elem_t ds4_globals_table[] = {
    { MP_ROM_QSTR(MP_QSTR___name__), MP_ROM_QSTR(MP_QSTR_ds4) },
    { MP_ROM_QSTR(MP_QSTR_start), MP_ROM_PTR(&ds4_start_obj) },
    { MP_ROM_QSTR(MP_QSTR_read), MP_ROM_PTR(&ds4_read_obj) },
    { MP_ROM_QSTR(MP_QSTR_color), MP_ROM_PTR(&ds4_color_obj) },
    { MP_ROM_QSTR(MP_QSTR_rumble), MP_ROM_PTR(&ds4_rumble_obj) },
    { MP_ROM_QSTR(MP_QSTR_pairing), MP_ROM_PTR(&ds4_pairing_obj) },
    { MP_ROM_QSTR(MP_QSTR_forget), MP_ROM_PTR(&ds4_forget_obj) },
    { MP_ROM_QSTR(MP_QSTR_drop), MP_ROM_PTR(&ds4_drop_obj) },
    { MP_ROM_QSTR(MP_QSTR_info), MP_ROM_PTR(&ds4_info_obj) },
};
static MP_DEFINE_CONST_DICT(ds4_globals, ds4_globals_table);

const mp_obj_module_t ds4_module = {
    .base = { &mp_type_module },
    .globals = (mp_obj_dict_t *)&ds4_globals,
};

MP_REGISTER_MODULE(MP_QSTR_ds4, ds4_module);
