#include <string.h>
#include "pico/unique_id.h"
#include "tusb.h"
static const tusb_desc_device_t dev = {
    .bLength = sizeof(dev), .bDescriptorType = TUSB_DESC_DEVICE, .bcdUSB = 0x0200,
    .bDeviceClass = TUSB_CLASS_MISC, .bDeviceSubClass = MISC_SUBCLASS_COMMON,
    .bDeviceProtocol = MISC_PROTOCOL_IAD, .bMaxPacketSize0 = 64,
    .idVendor = 0x1209, .idProduct = 0x0002, .bcdDevice = 0x0001,
    .iManufacturer = 1, .iProduct = 2, .iSerialNumber = 3, .bNumConfigurations = 1};
static const uint8_t cfg[] = {
    TUD_CONFIG_DESCRIPTOR(1, 2, 0, TUD_CONFIG_DESC_LEN + TUD_CDC_DESC_LEN, 0, 500),
    TUD_CDC_DESCRIPTOR(0, 0, 0x81, 8, 0x02, 0x82, 64)};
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
        else if (i == 2) s = "TaitoBall wire test";
        else if (i == 3) { pico_get_unique_board_id_string(id, sizeof id); s = id; }
        else return NULL;
        n = strlen(s);
        for (size_t k = 0; k < n; k++) b[1 + k] = s[k];
    }
    b[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * n + 2));
    return b;
}
