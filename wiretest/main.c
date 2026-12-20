// Wiring test: GP2 = D+, GP3 = D-. Checks the two data wires for shorts, then
// acts as a USB host and prints what a plugged-in keyboard or mouse sends.
#include <stdarg.h>
#include <stdio.h>
#include "hardware/clocks.h"
#include "hardware/gpio.h"
#include "pico/bootrom.h"
#include "pico/multicore.h"
#include "pico/stdlib.h"
#include "pico/util/queue.h"
#include "pio_usb.h"
#include "tusb.h"

#define DP 2
#define DM 3
typedef struct { char s[160]; } line_t;
// lib/Pico-PIO-USB is patched to read this: 1 = 4 mA, slow slew (the stock library's pads).
uint8_t tb_wire = 1;

static queue_t q;                 // core1 -> core0, so only core0 touches the CDC
static char wires[160];

static void say(const char *f, ...) {
    line_t l;
    va_list a;
    va_start(a, f);
    vsnprintf(l.s, sizeof l.s, f, a);
    va_end(a);
    queue_try_add(&q, &l);
}

static void wire_check(void) {
    bool up_p, up_m, dn_p, dn_m, join_pm, join_mp;
    gpio_init(DP); gpio_init(DM);
    gpio_pull_up(DP); gpio_pull_up(DM); sleep_ms(5);
    up_p = gpio_get(DP); up_m = gpio_get(DM);
    gpio_pull_down(DP); gpio_pull_down(DM); sleep_ms(5);
    dn_p = gpio_get(DP); dn_m = gpio_get(DM);
    // Opposite internal pulls only: nothing is ever driven into a short.
    gpio_pull_up(DP); gpio_pull_down(DM); sleep_ms(5);
    join_pm = gpio_get(DP) == gpio_get(DM);
    gpio_pull_down(DP); gpio_pull_up(DM); sleep_ms(5);
    join_mp = gpio_get(DP) == gpio_get(DM);
    gpio_disable_pulls(DP); gpio_disable_pulls(DM);
    bool ok = up_p && up_m && !dn_p && !dn_m && !join_pm && !join_mp;
    snprintf(wires, sizeof wires, "WIRES %s: D+ up=%d down=%d, D- up=%d down=%d, joined=%d%s",
             ok ? "OK" : "FAULT", up_p, dn_p, up_m, dn_m, join_pm || join_mp,
             ok ? "" : " (socket must be empty for this check)");
}

static uint8_t leds[CFG_TUH_DEVICE_MAX + 2];

static void core1_main(void) {
    // Hold both lines down weakly and wait: a powered keyboard pulls one of them up.
    gpio_pull_down(DP); gpio_pull_down(DM);
    int high = 0, beat = 0;
    while (high < 200) {
        bool p = gpio_get(DP), m = gpio_get(DM);
        high = (p || m) ? high + 1 : 0;
        if (++beat % 3000 == 0) say("LINES D+=%d D-=%d (nothing detected)", p, m);
        sleep_ms(1);
    }
    say("DETECTED D+=%d D-=%d", gpio_get(DP), gpio_get(DM));
    sleep_ms(20);
    pio_usb_configuration_t c = PIO_USB_DEFAULT_CONFIG;
    c.pin_dp = DP;
    tuh_configure(1, TUH_CFGID_RPI_PIO_USB_CONFIGURATION, &c);
    tuh_init(1);
    say("host started");
    uint32_t next = 0;
    while (true) {
        tuh_task();
        uint32_t now = to_ms_since_boot(get_absolute_time());
        if ((int32_t)(now - next) >= 0) {
            next = now + 2000;
            say("LINES D+=%d D-=%d frame=%lu", gpio_get(DP), gpio_get(DM),
                (unsigned long)pio_usb_host_get_frame_number());
        }
    }
}

void tuh_mount_cb(uint8_t d) {
    uint16_t v = 0, p = 0;
    tuh_vid_pid_get(d, &v, &p);
    say("PLUGGED IN %u: %04x:%04x speed=%s", d, v, p,
        tuh_speed_get(d) == TUSB_SPEED_LOW ? "low" : "full");
}
void tuh_umount_cb(uint8_t d) { say("UNPLUGGED %u", d); }
void tuh_hid_mount_cb(uint8_t d, uint8_t i, uint8_t const *desc, uint16_t len) {
    (void)desc;
    say("HID %u.%u protocol=%u descriptor=%u bytes", d, i, tuh_hid_interface_protocol(d, i), len);
    if (!tuh_hid_receive_report(d, i)) say("ERROR cannot ask for reports");
}
void tuh_hid_report_received_cb(uint8_t d, uint8_t i, uint8_t const *r, uint16_t len) {
    char b[100];
    int n = 0;
    for (uint16_t k = 0; k < len && k < 24; k++) n += snprintf(b + n, sizeof b - n, " %02x", r[k]);
    b[n] = 0;
    say("REPORT %u.%u:%s", d, i, b);
    // Any key on a boot keyboard flips its Caps Lock light: proves the other direction.
    if (tuh_hid_interface_protocol(d, i) == HID_ITF_PROTOCOL_KEYBOARD && len >= 3 && r[2] && d < sizeof leds) {
        leds[d] ^= 2;
        tuh_hid_set_report(d, i, 0, HID_REPORT_TYPE_OUTPUT, &leds[d], 1);
    }
    if (!tuh_hid_receive_report(d, i)) say("ERROR cannot ask for reports");
}

// Opening the port at 1200 baud goes to the bootloader, like the Arduino boards.
void tud_cdc_line_coding_cb(uint8_t itf, cdc_line_coding_t const *c) {
    (void)itf;
    if (c->bit_rate == 1200) reset_usb_boot(0, 0);
}

int main(void) {
    set_sys_clock_khz(120000, true);
    wire_check();
    queue_init(&q, sizeof(line_t), 48);
    multicore_reset_core1();
    multicore_launch_core1(core1_main);
    tud_init(0);
    uint32_t next = 0;
    while (true) {
        tud_task();
        if (!tud_cdc_connected()) continue;
        uint32_t now = to_ms_since_boot(get_absolute_time());
        if ((int32_t)(now - next) >= 0) {
            next = now + 3000;
            tud_cdc_write_str("wiretest 0.2 ");
            tud_cdc_write_str(wires);
            tud_cdc_write_str("\r\n");
        }
        line_t l;
        while (tud_cdc_write_available() > sizeof l.s + 2 && queue_try_remove(&q, &l)) {
            tud_cdc_write_str(l.s);
            tud_cdc_write_str("\r\n");
        }
        tud_cdc_write_flush();
    }
}
