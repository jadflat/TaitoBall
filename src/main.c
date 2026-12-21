// TaitoBall: Taito Paddle & Trackball controller -> MiSTer, with a faster ball.
// Core 1 is the USB host for the controller (GP2 = D+, GP3 = D-), core 0 is the
// USB device the MiSTer sees.
#include <stdio.h>
#include <string.h>
#include "hardware/clocks.h"
#include "hardware/flash.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "hardware/vreg.h"
#include "hardware/watchdog.h"
#include "pico/bootrom.h"
#include "pico/flash.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"
#include "pico/util/queue.h"
#include "pio_usb.h"
#include "pio_usb_ll.h"
#include "tusb.h"
#include "logic.h"

#ifdef BOARD_FEATHER    // Feather RP2040 USB Host: host D+ GP16/D- GP17, 5V switch GP18, NeoPixel GP21 (power GP20)
#define DP 16
#define LED 21
#define LED_PWR 20
#define VBUS_EN 18
#elif defined(BOARD_PICO)   // Raspberry Pi Pico: socket on GP2/GP3 like the Zero, plain LED on GP25
#define DP 2
#define LED 25
#define LED_PLAIN
#elif defined(BOARD_PICOW)  // Pico W: socket on GP2/GP3; its LED hangs off the radio chip, so no light
#define DP 2
#else
#define DP 2
#define LED 16
#endif
enum { M_REPORT, M_ON, M_OFF };
typedef struct { uint8_t kind, r[5]; } msg_t;
static queue_t q;                       // core 1 -> core 0

// ---- core 1: the controller ------------------------------------------------
static volatile uint16_t seen_vid, seen_pid;
static volatile uint8_t taito_dev;
static volatile uint8_t n_mount, n_umount;
extern volatile uint8_t tb_ctl[4];
void tuh_mount_cb(uint8_t d) { (void)d; n_mount++; }
void tuh_umount_cb(uint8_t d) { (void)d; n_umount++; }
static volatile uint32_t n_reports, n_lost;

static void post(uint8_t kind, const uint8_t *r) {
    msg_t m = {.kind = kind};
    if (r) memcpy(m.r, r, 5);
    if (!queue_try_add(&q, &m)) n_lost++;
}
void tuh_hid_mount_cb(uint8_t d, uint8_t i, uint8_t const *desc, uint16_t len) {
    (void)desc; (void)len;
    uint16_t v = 0, p = 0;
    tuh_vid_pid_get(d, &v, &p);
    seen_vid = v; seen_pid = p;
    if (v != 0x0AE4 || p != 0x0701 || i != 0) return;
    taito_dev = d;
    post(M_ON, NULL);
    tuh_hid_receive_report(d, i);
}
void tuh_hid_umount_cb(uint8_t d, uint8_t i) {
    (void)i;
    if (d == taito_dev) { taito_dev = 0; post(M_OFF, NULL); }
}
void tuh_hid_report_received_cb(uint8_t d, uint8_t i, uint8_t const *r, uint16_t len) {
    if (d == taito_dev && len >= 5) { n_reports++; post(M_REPORT, r); }
    tuh_hid_receive_report(d, i);
}
static void core1_main(void) {
    flash_safe_execute_core_init();     // lets core 0 pause this core to save settings
    pio_usb_configuration_t c = PIO_USB_DEFAULT_CONFIG;
    c.pin_dp = DP;
    tuh_configure(1, TUH_CFGID_RPI_PIO_USB_CONFIGURATION, &c);
    tuh_init(1);
    while (true) tuh_task();
}

// ---- settings: last flash sector, a new 256-byte page each time --------------
#define SECTOR (PICO_FLASH_SIZE_BYTES - FLASH_SECTOR_SIZE)
#define PAGES (int)(FLASH_SECTOR_SIZE / FLASH_PAGE_SIZE)
typedef struct { uint32_t magic; uint8_t ball, spin, chk, pad; } save_t;
#define MAGIC 0x4C414254u
static const uint8_t *page_at(int i) { return (const uint8_t *)(XIP_BASE + SECTOR + i * FLASH_PAGE_SIZE); }
static uint8_t chk(const save_t *s) { return (uint8_t)(0x5A ^ s->ball ^ (s->spin << 4)); }
static int next_page;

static void settings_load(uint8_t *ball, uint8_t *spin) {
    *ball = BALL_DEFAULT; *spin = SPIN_DEFAULT;
    for (next_page = 0; next_page < PAGES; next_page++) {
        save_t s;
        memcpy(&s, page_at(next_page), sizeof s);
        if (s.magic == 0xFFFFFFFFu) break;
        if (s.magic == MAGIC && s.chk == chk(&s)) { *ball = s.ball; *spin = s.spin; }
    }
}
static void __no_inline_not_in_flash_func(do_save)(void *page) {
    if (next_page >= PAGES) { flash_range_erase(SECTOR, FLASH_SECTOR_SIZE); next_page = 0; }
    flash_range_program(SECTOR + next_page * FLASH_PAGE_SIZE, page, FLASH_PAGE_SIZE);
}
static int settings_save(uint8_t ball, uint8_t spin) {
    static uint8_t page[FLASH_PAGE_SIZE];
    memset(page, 0xFF, sizeof page);
    save_t s = {.magic = MAGIC, .ball = ball, .spin = spin, .pad = 0xFF};
    s.chk = chk(&s);
    memcpy(page, &s, sizeof s);
    int rc = flash_safe_execute(do_save, page, 100);
    if (rc == PICO_OK) next_page++;
    return rc;
}

// ---- the light (WS2812 on GP16; R and B at equal levels, see led_show) --------
static uint32_t fast = 1;             // 1 = 120 MHz, 2 = 240 MHz
#if defined(LED_PLAIN)
// one plain LED: on = controller found, slow blink = waiting, off = a flash
static void led_show(uint32_t rgb) {
    gpio_put(LED, rgb == 0x001000 || (rgb == 0x000010 && (time_us_32() >> 19 & 1)));
}
#elif !defined(LED)
static void led_show(uint32_t rgb) { (void)rgb; }
#else
static void __no_inline_not_in_flash_func(led_bits)(uint32_t v) {
    uint32_t f = save_and_disable_interrupts();
    for (int i = 23; i >= 0; i--) {         // 120 MHz: 0.35/0.9 us or 0.8/0.45 us
        bool one = v >> i & 1;
        sio_hw->gpio_set = 1u << LED;
        busy_wait_at_least_cycles((one ? 90 : 36) * fast);
        sio_hw->gpio_clr = 1u << LED;
        busy_wait_at_least_cycles((one ? 42 : 96) * fast);
    }
    restore_interrupts(f);
}
static void led_show(uint32_t rgb) {
    static uint32_t last = 0xFF000000u;
    if (rgb == last) return;
    last = rgb;
#ifdef BOARD_FEATHER    // the Feather's NeoPixel takes green first
    rgb = (rgb >> 8 & 0xFF00) | (rgb << 8 & 0xFF0000) | (rgb & 0xFF);
#endif
    led_bits(rgb);
}
#endif

// ---- core 0 -------------------------------------------------------------------
static logic_t l;
static uint8_t last_r[5];
static int32_t in_x, in_y, in_w, out_x, out_y, out_w, pc_x;
static int save_rc = 1;
static uint32_t boot_at;
extern volatile uint32_t tb_diag[8];    // lib/Pico-PIO-USB, pio_usb_host.c
extern volatile uint8_t tb_bad[12];
static bool diag;
uint8_t tb_wire;

uint16_t tud_hid_get_report_cb(uint8_t itf, uint8_t id, hid_report_type_t type, uint8_t *b, uint16_t len) {
    (void)id;
    if (itf != 2 || type != HID_REPORT_TYPE_FEATURE || len < 63) return 0;
    memset(b, 0, 63);
    if (diag) {
        diag = false;
        for (int i = 0; i < 8; i++) { uint32_t v = tb_diag[i]; memcpy(b + 4 * i, &v, 4); }
        for (int i = 0; i < 12; i++) b[32 + i] = tb_bad[i];
        root_port_t *r = PIO_USB_ROOT_PORT(0);
        b[44] = r->connected; b[45] = r->suspended; b[46] = r->is_fullspeed; b[47] = r->initialized;
        uint32_t f = pio_usb_host_get_frame_number();
        memcpy(b + 48, &f, 4);
        for (int i = 0; i < 64; i++) {        // the two wires, sampled
            uint32_t g = gpio_get_all() >> DP & 3;
            b[52 + g]++;
            busy_wait_us(7);
        }
        b[56] = n_mount; b[57] = n_umount;
        memcpy(b + 58, (const void *)tb_ctl, 4);
        return 63;
    }
    // fixed layout, read by tools/ctl.py
    int32_t v[6] = {in_x, in_y, in_w, out_x, out_y, out_w};
    uint32_t n = n_reports, lost = n_lost;
    uint16_t seen[2] = {seen_vid, seen_pid};
    strncpy((char *)b, VERSION_STR, 7);
    b[8] = taito_dev; b[9] = l.ball; b[10] = l.spin; b[11] = (uint8_t)(int8_t)save_rc;
    memcpy(b + 12, v, 24); memcpy(b + 36, &n, 4); memcpy(b + 40, &lost, 4);
    memcpy(b + 44, seen, 4); memcpy(b + 48, last_r, 5);
    return 63;
}
void tud_hid_set_report_cb(uint8_t itf, uint8_t id, hid_report_type_t type, uint8_t const *b, uint16_t len) {
    (void)id; (void)type;
    if (itf != 2 || len < 2) return;
    if (b[0] == 'B' && b[1] < N_BALL) { l.ball = b[1]; l.event = EV_CHANGED; }
    if (b[0] == 'S' && b[1] < N_SPIN) { l.spin = b[1]; l.event = EV_CHANGED; }
    if (b[0] == 'D') diag = true;
    if (b[0] == 'W') {                  // wire drive, +8 = 240 MHz, until the next restart
        watchdog_hw->scratch[0] = 0x54420000u | b[1];
        watchdog_reboot(0, 0, 50);
    }
    if (b[0] == 'R' && b[1] == 'B') boot_at = to_ms_since_boot(get_absolute_time()) + 100;
}

int main(void) {
    uint8_t w = 15;     // 240 MHz: at 120 the ACK reaches the Taito controller too late
    if (watchdog_hw->scratch[0] >> 16 == 0x5442) { w = (uint8_t)watchdog_hw->scratch[0]; watchdog_hw->scratch[0] = 0; }
    tb_wire = w & 7;
    if (w & 8) vreg_set_voltage(VREG_VOLTAGE_1_20);
    sleep_ms(2);
    set_sys_clock_khz(w & 8 ? 240000 : 120000, true);
    fast = w & 8 ? 2 : 1;
#ifdef LED
    gpio_init(LED); gpio_set_dir(LED, GPIO_OUT);
#endif
#ifdef BOARD_FEATHER
    gpio_init(LED_PWR); gpio_set_dir(LED_PWR, GPIO_OUT); gpio_put(LED_PWR, 1);
    gpio_init(VBUS_EN); gpio_set_dir(VBUS_EN, GPIO_OUT); gpio_put(VBUS_EN, 1);   // 5V to the USB-A port
#endif
    uint8_t ball, spin;
    settings_load(&ball, &spin);
    logic_init(&l, ball, spin);
    queue_init(&q, sizeof(msg_t), 64);
    multicore_reset_core1();
    multicore_launch_core1(core1_main);
    tud_init(0);

    pad_rep_t sent = {.hat = 8};
    uint32_t flash_until = 0, save_at = 0;
    uint32_t flash_col = 0;
    while (true) {
        tud_task();
        uint32_t now = to_ms_since_boot(get_absolute_time());
        msg_t m;
        while (queue_try_remove(&q, &m)) {
            if (m.kind == M_REPORT) {
                memcpy(last_r, m.r, 5);
                in_x += (int8_t)m.r[2]; in_y += (int8_t)m.r[3]; in_w += (int8_t)m.r[4];
                logic_input(&l, m.r, now);
            } else logic_unplugged(&l);
        }
        if (l.event != EV_NONE) {
            flash_col = l.event == EV_LIMIT ? 0x300000 : 0x202020;   // red: end of the range
            flash_until = now + 150;
            if (l.event == EV_CHANGED) save_at = now + 2000;
            l.event = EV_NONE;
        }
        if (save_at && (int32_t)(now - save_at) >= 0) {
            save_at = 0;
            if (l.ball != ball || l.spin != spin) {
                save_rc = settings_save(l.ball, l.spin);
                if (save_rc == PICO_OK) { ball = l.ball; spin = l.spin; }
            }
        }
        if (tud_hid_n_ready(0)) {
            mouse_rep_t r;
            if (logic_mouse(&l, &r)) { tud_hid_n_report(0, 0, &r, sizeof r); out_x += r.x; out_y += r.y; }
        }
        if (tud_hid_n_ready(1)) {
            pad_rep_t r;
            bool dial = logic_pad(&l, &r, now);
            r.dial = (int8_t)-r.dial;   // clockwise = positive, on the dial and the PC mouse alike
            if (dial || r.buttons != sent.buttons || r.hat != sent.hat) {
                tud_hid_n_report(1, 0, &r, sizeof r);
                out_w += r.dial;
                pc_x += r.dial;
                sent = r;
            }
        }
        if (pc_x && tud_hid_n_ready(3)) {   // spinner as mouse X, for PCs
            int8_t x = (int8_t)(pc_x > 127 ? 127 : pc_x < -127 ? -127 : pc_x);
            uint8_t rep[3] = {0, (uint8_t)x, 0};   // buttons, X, Y
            tud_hid_n_report(3, 0, rep, sizeof rep);
            pc_x -= x;
        }
        // green = controller found, blue = waiting for it
        if (flash_until && (int32_t)(now - flash_until) >= 0) flash_until = 0;
        led_show(flash_until ? flash_col : taito_dev ? 0x001000 : 0x000010);
        if (boot_at && (int32_t)(now - boot_at) >= 0) reset_usb_boot(0, 0);
    }
}
