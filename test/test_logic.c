#include <stdio.h>
#include <string.h>
#include "../src/logic.h"
static int bad;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); bad++; } } while (0)
static logic_t l; static uint32_t t = 1000;
static void in(uint16_t b, int x, int y, int w) {
    uint8_t r[5] = {b & 255, b >> 8, (uint8_t)x, (uint8_t)y, (uint8_t)w};
    logic_input(&l, r, t);
}
static void drain(int *sx, int *sy, int *n) { mouse_rep_t m; *sx = *sy = *n = 0; while (logic_mouse(&l, &m)) { *sx += m.x; *sy += m.y; ++*n; } }
int main(void) {
    int x, y, n; pad_rep_t p;
    logic_init(&l, 99, 99); CHECK(l.ball == BALL_DEFAULT && l.spin == SPIN_DEFAULT);
    in(0, 2, -3, 0); drain(&x, &y, &n); CHECK(x == 16 && y == -24 && n == 1);
    in(0, 127, -128, 0); drain(&x, &y, &n); CHECK(x == 255 && y == -255 && n == 3);
    in(0, 0, 0, -2); CHECK(logic_pad(&l, &p, t) && p.dial == -2 && p.hat == 8 && !p.buttons);
    CHECK(!logic_pad(&l, &p, t));
    l.spin = 0; int s = 0; for (int i = 0; i < 7; i++) { in(0, 0, 0, 1); logic_pad(&l, &p, t); s += p.dial; } CHECK(s == 1);
    in(0, 0, 0, 1); logic_pad(&l, &p, t); CHECK(p.dial == 1);
    in(T_A | T_START, 0, 0, 0); logic_pad(&l, &p, t); CHECK(p.buttons == (1 | 1 << 11));
    in(0, 0, 0, 0); logic_pad(&l, &p, t); CHECK(!p.buttons);
    // Home tap: nothing while held, a tap on release
    in(T_HOME, 0, 0, 0); logic_pad(&l, &p, t); CHECK(!p.buttons);
    t += 300; in(0, 0, 0, 0); logic_pad(&l, &p, t); CHECK(p.buttons == 1 << 12);
    t += 119; logic_pad(&l, &p, t); CHECK(p.buttons == 1 << 12);
    t += 2; logic_pad(&l, &p, t); CHECK(!p.buttons);
    // Home + A: one step, A hidden even after Home is let go, no tap
    n = l.ball; in(T_HOME, 0, 0, 0); in(T_HOME | T_A, 0, 0, 0); in(T_HOME | T_A, 0, 0, 0);
    CHECK(l.ball == n + 1 && l.event == EV_CHANGED); logic_pad(&l, &p, t); CHECK(!p.buttons);
    in(T_A, 0, 0, 0); logic_pad(&l, &p, t); CHECK(!p.buttons);
    in(0, 0, 0, 0); logic_pad(&l, &p, t); CHECK(!p.buttons);
    in(T_A, 0, 0, 0); logic_pad(&l, &p, t); CHECK(p.buttons == 1); in(0, 0, 0, 0);
    // limits
    for (int i = 0; i < 40; i++) { in(T_HOME, 0, 0, 0); in(T_HOME | T_A, 0, 0, 0); } CHECK(l.ball == N_BALL - 1 && l.event == EV_LIMIT);
    for (int i = 0; i < 40; i++) { in(T_HOME, 0, 0, 0); in(T_HOME | T_START, 0, 0, 0); } CHECK(l.spin == 0 && l.event == EV_LIMIT);
    in(T_HOME | T_CREDIT, 0, 0, 0); CHECK(l.spin == 1); in(0, 0, 0, 0);
    // Home + roll = d-pad, the mouse stays still, no Home tap
    t += 1000; logic_pad(&l, &p, t); in(T_HOME, 0, 0, 0);
    int presses = 0, was = 8, dir = 8;
    for (int i = 0; i < 100; i++, t += 10) { in(T_HOME, 0, i < 7 ? 3 : 0, 0); logic_pad(&l, &p, t); if (p.hat != 8 && was == 8) { presses++; dir = p.hat; } was = p.hat; }
    CHECK(presses == 2 && dir == 4); drain(&x, &y, &n); CHECK(!n);
    in(0, 0, 0, 0); logic_pad(&l, &p, t); CHECK(!p.buttons && p.hat == 8);
    // d-pad still works 30 days after the last press
    t += 30u * 86400000u; in(T_HOME, 0, 0, 0); in(T_HOME, 20, 0, 0); logic_pad(&l, &p, t); CHECK(p.hat == 2);
    t += 1000; logic_pad(&l, &p, t); in(0, 0, 0, 0); logic_pad(&l, &p, t);
    in(T_A, 5, 5, 5); logic_unplugged(&l); CHECK(!logic_pad(&l, &p, t) && !p.buttons && p.hat == 8 && l.spin == 1);
    drain(&x, &y, &n); CHECK(!n);
    puts(bad ? "FAILED" : "all tests pass"); return bad != 0;
}
