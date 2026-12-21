// Taito report in, mouse + gamepad reports out. No hardware here: test/ builds it on the PC.
#pragma once
#include <stdbool.h>
#include <stdint.h>

// Taito button bits (report bytes 0 and 1)
#define T_START  0x002   // top left
#define T_CREDIT 0x004   // top right
#define T_HOME   0x010   // top centre
#define T_B      0x080   // left
#define T_A      0x100   // right

#define N_BALL 14
#define N_SPIN 9
extern const uint8_t ball_steps[N_BALL];   // x1 .. x32
extern const uint16_t spin_steps[N_SPIN];  // percent
#define BALL_DEFAULT 6   // x8
#define SPIN_DEFAULT 3   // 100 %

typedef struct __attribute__((packed)) { uint8_t buttons; int8_t x, y; } mouse_rep_t;
typedef struct __attribute__((packed)) { uint16_t buttons; uint8_t hat; int8_t dial; } pad_rep_t;

enum { EV_NONE, EV_CHANGED, EV_LIMIT };

typedef struct {
    uint8_t ball, spin;        // step numbers
    uint8_t event;             // EV_*, for the light; the caller clears it
    int32_t mx, my;            // mouse counts still to send
    int32_t dial;              // spinner counts still to send
    int32_t spin_rem;          // hundredths left over
    uint16_t taito;            // buttons held now
    uint16_t shortcut;         // buttons used with Home: hidden until let go
    bool home_used;            // Home was part of a shortcut, so no tap on release
    uint32_t home_tap_until;   // Home is sent as a tap until this time
    bool tapping;
    int32_t rx, ry;            // rolling while Home is held
    uint8_t hat;               // 0-7, 8 = centre
    uint32_t hat_until, hat_off_at;
} logic_t;

void logic_init(logic_t *l, uint8_t ball, uint8_t spin);
void logic_input(logic_t *l, const uint8_t r[5], uint32_t now_ms);
void logic_unplugged(logic_t *l);
bool logic_mouse(logic_t *l, mouse_rep_t *out);               // true = something to send
bool logic_pad(logic_t *l, pad_rep_t *out, uint32_t now_ms);  // true = the dial moved
