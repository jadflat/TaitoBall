// What the host sees: a mouse (the ball), a gamepad with a dial (buttons and
// spinner), a second mouse that moves X with the spinner (for PCs), and a
// vendor page that only tools/ctl.py uses.
// Linux gives the dial code 7, which MiSTer reads as a spinner on any gamepad.
// The spinner mouse has no left button, so Linux makes no /dev/input/mouseN
// for it and MiSTer never mixes it into the ball's mouse.
#include <string.h>
#include "pico/unique_id.h"
#include "tusb.h"

static const uint8_t rd_mouse[] = {
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x09, 0x01, 0xA1, 0x00,  // mouse, pointer
    0x05, 0x09, 0x19, 0x01, 0x29, 0x03, 0x15, 0x00, 0x25, 0x01,  // 3 buttons (never pressed; Linux
    0x95, 0x03, 0x75, 0x01, 0x81, 0x02, 0x95, 0x05, 0x81, 0x03,  // wants them on a mouse)
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x15, 0x81, 0x25, 0x7F,  // X, Y relative
    0x75, 0x08, 0x95, 0x02, 0x81, 0x06, 0xC0, 0xC0};
static const uint8_t rd_pad[] = {
    0x05, 0x01, 0x09, 0x05, 0xA1, 0x01,                          // gamepad
    0x05, 0x09, 0x19, 0x01, 0x29, 0x10, 0x15, 0x00, 0x25, 0x01,  // 16 buttons
    0x95, 0x10, 0x75, 0x01, 0x81, 0x02,
    0x05, 0x01, 0x09, 0x39, 0x15, 0x00, 0x25, 0x07, 0x35, 0x00,  // hat
    0x46, 0x3B, 0x01, 0x65, 0x14, 0x75, 0x04, 0x95, 0x01, 0x81, 0x42,
    0x65, 0x00, 0x45, 0x00, 0x81, 0x03,                          // padding
    0x09, 0x37, 0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x81, 0x06,  // dial, relative
    0xC0};
static const uint8_t rd_spin[] = {
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x09, 0x01, 0xA1, 0x00,  // mouse, pointer
    0x05, 0x09, 0x19, 0x04, 0x29, 0x05, 0x15, 0x00, 0x25, 0x01,  // buttons 4-5 only (never pressed)
    0x95, 0x02, 0x75, 0x01, 0x81, 0x02, 0x95, 0x06, 0x81, 0x03,
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31, 0x15, 0x81, 0x25, 0x7F,  // X = spinner, Y = 0
    0x75, 0x08, 0x95, 0x02, 0x81, 0x06, 0xC0, 0xC0};
static const uint8_t rd_ctl[] = {
    0x06, 0x42, 0xFF, 0x09, 0x01, 0xA1, 0x01, 0x15, 0x00, 0x26, 0xFF, 0x00,
    0x75, 0x08, 0x95, 0x3F, 0x09, 0x02, 0xB1, 0x02, 0xC0};       // 63-byte feature report

uint8_t const *tud_hid_descriptor_report_cb(uint8_t i) {
    return i == 0 ? rd_mouse : i == 1 ? rd_pad : i == 2 ? rd_ctl : rd_spin;
}

static const tusb_desc_device_t dev = {
    .bLength = sizeof(dev), .bDescriptorType = TUSB_DESC_DEVICE, .bcdUSB = 0x0200,
    .bMaxPacketSize0 = 64, .idVendor = 0x1209, .idProduct = 0x0001, .bcdDevice = 0x0008,
    .iManufacturer = 1, .iProduct = 2, .iSerialNumber = 3, .bNumConfigurations = 1};
static const uint8_t cfg[] = {
    TUD_CONFIG_DESCRIPTOR(1, 4, 0, TUD_CONFIG_DESC_LEN + 4 * TUD_HID_DESC_LEN, 0, 500),
    TUD_HID_DESCRIPTOR(0, 0, HID_ITF_PROTOCOL_NONE, sizeof rd_mouse, 0x81, 8, 1),
    TUD_HID_DESCRIPTOR(1, 0, HID_ITF_PROTOCOL_NONE, sizeof rd_pad, 0x82, 8, 1),
    TUD_HID_DESCRIPTOR(2, 0, HID_ITF_PROTOCOL_NONE, sizeof rd_ctl, 0x83, 64, 100),
    TUD_HID_DESCRIPTOR(3, 0, HID_ITF_PROTOCOL_NONE, sizeof rd_spin, 0x84, 8, 1)};
uint8_t const *tud_descriptor_device_cb(void) { return (uint8_t const *)&dev; }
uint8_t const *tud_descriptor_configuration_cb(uint8_t i) { (void)i; return cfg; }
uint16_t const *tud_descriptor_string_cb(uint8_t i, uint16_t lang) {
    (void)lang;
    static uint16_t b[34];
    char id[2 * PICO_UNIQUE_BOARD_ID_SIZE_BYTES + 1];
    const char *s;
    size_t n;
    if (i == 0) { b[1] = 0x0409; n = 1; }
    else {
        if (i == 1) s = "TaitoBall";
        else if (i == 2) s = "Trackball MiSTer-A1";   // MiSTer looks for "MiSTer-A1"
        else if (i == 3) { pico_get_unique_board_id_string(id, sizeof id); s = id; }
        else return NULL;
        n = strlen(s);
        for (size_t k = 0; k < n; k++) b[1 + k] = s[k];
    }
    b[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * n + 2));
    return b;
}
