#include "logic.h"
#include <string.h>

const uint8_t ball_steps[N_BALL] = {1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 20, 24, 32};
const uint16_t spin_steps[N_SPIN] = {25, 50, 75, 100, 150, 200, 300, 400, 600};

#define TAP_MS 120
#define BACKLOG 255        // the most one MiSTer mouse update can carry
#define ROLL_STEP 10       // counts of rolling per d-pad press
#define HAT_ON_MS 60
#define HAT_OFF_MS 60

static int32_t clamp(int32_t v, int32_t m) { return v > m ? m : v < -m ? -m : v; }
static int32_t mag(int32_t v) { return v < 0 ? -v : v; }

void logic_init(logic_t *l, uint8_t ball, uint8_t spin) {
    memset(l, 0, sizeof *l);
    l->ball = ball < N_BALL ? ball : BALL_DEFAULT;
    l->spin = spin < N_SPIN ? spin : SPIN_DEFAULT;
    l->hat = 8;
}

void logic_unplugged(logic_t *l) { uint8_t b = l->ball, s = l->spin; logic_init(l, b, s); }

static void step(logic_t *l, uint8_t *v, int d, int n) {
    int x = *v + d;
    if (x < 0 || x >= n) { l->event = EV_LIMIT; return; }
    *v = (uint8_t)x;
    l->event = EV_CHANGED;
}

void logic_input(logic_t *l, const uint8_t r[5], uint32_t now) {
    uint16_t b = r[0] | (uint16_t)((r[1] & 1) << 8);
    uint16_t down = b & ~l->taito, up = l->taito & ~b;
    int32_t x = (int8_t)r[2], y = (int8_t)r[3], w = (int8_t)r[4];
    l->taito = b;
    l->shortcut &= b;

    if (down & T_HOME) { l->home_used = false; l->rx = l->ry = 0; }
    if (b & T_HOME) {
        uint16_t k = down & (T_A | T_B | T_START | T_CREDIT);
        if (k) { l->home_used = true; l->shortcut |= k; }
        if (k & T_A) step(l, &l->ball, 1, N_BALL);
        if (k & T_B) step(l, &l->ball, -1, N_BALL);
        if (k & T_CREDIT) step(l, &l->spin, 1, N_SPIN);
        if (k & T_START) step(l, &l->spin, -1, N_SPIN);
        // Home held: the ball works as a d-pad instead
        l->rx = clamp(l->rx + x, 4 * ROLL_STEP);
        l->ry = clamp(l->ry + y, 4 * ROLL_STEP);
    } else {
        int32_t g = ball_steps[l->ball];
        l->mx = clamp(l->mx + x * g, BACKLOG);
        l->my = clamp(l->my + y * g, BACKLOG);
    }
    if ((up & T_HOME) && !l->home_used) { l->tapping = true; l->home_tap_until = now + TAP_MS; }

    l->spin_rem += w * spin_steps[l->spin];
    l->dial = clamp(l->dial + l->spin_rem / 100, BACKLOG);
    l->spin_rem %= 100;
}

bool logic_mouse(logic_t *l, mouse_rep_t *o) {
    memset(o, 0, sizeof *o);
    if (!l->mx && !l->my) return false;
    o->x = (int8_t)clamp(l->mx, 127); l->mx -= o->x;
    o->y = (int8_t)clamp(l->my, 127); l->my -= o->y;
    return true;
}

bool logic_pad(logic_t *l, pad_rep_t *o, uint32_t now) {
    static const struct { uint16_t t; uint8_t bit; } map[] = {
        {T_A, 0}, {T_B, 1}, {T_CREDIT, 10}, {T_START, 11},     // A, B, Select, Start
        {0x001, 3}, {0x008, 4}, {0x020, 6}, {0x040, 7},        // not on the case, passed on anyway
    };
    uint16_t held = l->taito & ~l->shortcut;
    memset(o, 0, sizeof *o);
    for (unsigned i = 0; i < sizeof map / sizeof map[0]; i++)
        if (held & map[i].t) o->buttons |= (uint16_t)(1u << map[i].bit);
    if (l->tapping) {
        if ((int32_t)(now - l->home_tap_until) < 0) o->buttons |= 1u << 12;   // Mode
        else l->tapping = false;
    }

    if (l->hat != 8 && (int32_t)(now - l->hat_until) >= 0) { l->hat = 8; l->hat_next = now + HAT_OFF_MS; }
    if ((l->taito & T_HOME) && l->hat == 8 && (int32_t)(now - l->hat_next) >= 0) {
        bool horiz = mag(l->rx) > mag(l->ry);
        int32_t v = horiz ? l->rx : l->ry;
        if (mag(v) >= ROLL_STEP) {
            l->hat = horiz ? (v > 0 ? 2 : 6) : (v > 0 ? 4 : 0);
            l->hat_until = now + HAT_ON_MS;
            l->home_used = true;
            if (horiz) { l->rx -= v > 0 ? ROLL_STEP : -ROLL_STEP; l->ry = 0; }
            else { l->ry -= v > 0 ? ROLL_STEP : -ROLL_STEP; l->rx = 0; }
        }
    }
    o->hat = l->hat;
    o->dial = (int8_t)clamp(l->dial, 127);
    l->dial -= o->dial;
    return o->dial != 0;
}
