"""Case for the Taito trackball adapter, v7 (the board sits beside the socket, its 5 end pins GP9-GP13 cut to 1.2 mm stubs): two half shells that snap together, press tabs for BOOT and RESET. Run: FreeCADCmd mkcase.py -> STL + STEP.
X = socket end (0) to USB-C end, Y = button side (0) to wire side, Z = up. mm.
The Zero stands on its long edge, 5V row up, buttons facing the Y=0 wall."""
import os, math
import FreeCAD, Part, MeshPart
from FreeCAD import Vector as V

OUT = os.path.dirname(os.path.abspath(__file__))
VER = "v8"
L, W, WALL, FLOOR = 49.5, 33.9, 2.6, 1.6
TOP = 19.9                       # underside of the lid
LID = 1.6
CY = 21.0                       # socket centre line
# socket, measured from the ruler photos (flat face down, label up)
NOSE = 8.0                       # front block = length of the metal shell, 8.4
ZF = 4.1                         # flat face of the black body sits here
SH_W, SH_T, SH_UP = 13.2, 5.7, 2.4     # shell width, thickness, height above the flat face
BB_L, BB_W, BB_T = 14.1, 19.8, 13.2    # black body
BN_W, BN_T = 15.6, 10.0                # its narrow front part
BACK = NOSE + BB_L + 0.5         # stop behind the black body
# Zero, from Waveshare's STEP and drawing
XR = L - 1.3                       # USB-C edge of the board
BL, BH, BT = 23.5, 18.0, 1.1
T = 7.3                          # component face of the board
CU = 3.25                        # USB-C shell height
SEAM = ZF + SH_UP + SH_T + .4    # the halves part just above the USB-A shell
CH, RAD = 1.5, 4.0               # outer chamfer and corner radius


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl_y(x, z, d, y0, y1):
    return Part.makeCylinder(d / 2, y1 - y0, V(x, y0, z), V(0, 1, 0))


def vfillet(s, r):
    return s.makeFillet(r, [e for e in s.Edges if abs(e.BoundBox.ZLength) > 1 and e.BoundBox.XLength < .01 and e.BoundBox.YLength < .01])


def chamfer_z(s, z, c):
    return s.makeChamfer(c, [e for e in s.Edges if e.BoundBox.ZLength < .01 and abs(e.BoundBox.ZMin - z) < .01])


def slot(x, y0, y1, z0, z1, w=1.8):
    return box(x - w / 2, x + w / 2, y0, y1, z0, z1)


def prism_z(pts, z0, z1):
    q = [V(x, y, z0) for x, y in pts]
    return Part.Face(Part.makePolygon(q + q[:1])).extrude(V(0, 0, z1 - z0))


ZT = TOP + LID
outer = chamfer_z(chamfer_z(vfillet(box(0, L, 0, W, 0, ZT), RAD), 0, CH), ZT, CH)

# ---- the hollow inside, closed all round
bw, bn = BB_W / 2 + .4, BN_W / 2 + .45
SLW, SLZ = SH_W + .9, ZF + SH_UP - .5
CZ, CYC = FLOOR + BH - 8.94, T - CU / 2
CS0, CS1 = T - CU - .4, T + .3
hollow = [box(BACK + 1.8, XR + .1, WALL, W - WALL, FLOOR, TOP),                     # wires and board
          box(NOSE, NOSE + 3, CY - bn, CY + bn, ZF, ZF + BN_T + .4),                # black body, narrow part
          prism_z([(NOSE + 2.9, CY - bn), (NOSE + 2.9, CY + bn), (NOSE + 3, CY + bw), (BACK, CY + bw), (BACK, CY - bw),
                   (NOSE + 3, CY - bw)], ZF, ZF + BB_T + .3),                       # black body, wide part
          box(BACK - 1, BACK + 3, CY - 8.8, CY + 8.8, ZF + 1.2, ZF + BB_T + .3),    # throat between the rear stops
          box(-1, NOSE + 1, CY - SLW / 2, CY + SLW / 2, SLZ, SEAM),                 # USB-A shell
          box(XR - .5, L + 1, CS0, CS1, CZ - 5.3, CZ + 5.3)]                        # USB-C: its 1.2 mm overhang fills this
body = outer.cut(hollow[0].fuse(hollow[1:]))
# what holds the board: pads at the solder tips, lips behind the yellow plastic, its end is against the block behind the socket
PX0, PX1 = XR - 12.2, XR - 6.4            # clear of the press tabs, the plugs and the USB-C shell
PADY = T - 2.1                            # solder tips stand about 1.8 proud
LIPY = T + BT + 2.54 + .3
body = body.fuse([box(PX0, PX1, WALL - .5, PADY, FLOOR - .5, FLOOR + 2.4),
                  box(XR - 20.5, XR - 11.0, LIPY, LIPY + 2.0, FLOOR - .5, FLOOR + .85),
                  box(PX0, PX1, WALL - .5, PADY, TOP - 2.6, TOP + .5),
                  box(PX0, PX1, LIPY, LIPY + 2.0, TOP - 1.15, TOP + .5)])
base = body.common(box(-1, L + 1, -1, W + 1, -1, SEAM))
lid = body.common(box(-1, L + 1, -1, W + 1, SEAM, ZT + 1))

# ---- snap joint: a lip on the base's long sides goes up inside the lid's walls
LIP_T, LIP_H, GAP, BUMP = 1.3, 4.2, .15, .4
LX0, LX1 = RAD + .5, XR - .6
LIPS = {0: [(LX0, 16.0), (37.0, LX1)], 1: [(LX0, LX1)]}      # gap for the BOOT tab
BUMPS = [(5.5, 15, 0), (7, 19, 1), (38, 45.5, 0), (29, 45, 1)]


def ridge(x0, x1, side, out, zc, half):
    """triangular bar on the lip's outer face, pointing out of the case"""
    y, s = (WALL - LIP_T, -1) if side == 0 else (W - WALL + LIP_T, 1)
    pts = [V(x0, y - s * .3, zc - half), V(x0, y + s * out, zc), V(x0, y - s * .3, zc + half)]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(x1 - x0, 0, 0))


ZB = SEAM + 2.5                            # height of the bumps
for side in (0, 1):
    def yy(a, b):
        return (a, b) if side == 0 else (W - b, W - a)
    for xa, xb_ in LIPS[side]:
        lip = box(xa, xb_, *yy(WALL - LIP_T, WALL), SEAM - .5, SEAM + LIP_H)
        lip = lip.makeChamfer(.5, [e for e in lip.Edges if e.BoundBox.XLength > 1 and e.BoundBox.ZMin > SEAM + LIP_H - .01
                                   and abs(e.BoundBox.YMin - yy(WALL - LIP_T, WALL - LIP_T)[0]) < .01])
        base = base.fuse(lip)
        # room for it in the lid, with 1 mm for the lip to bend inwards where the lid is solid
        lid = lid.cut(box(xa - .3, xb_ + .3, *yy(WALL - LIP_T - GAP, WALL + 1.0), SEAM - 1, SEAM + LIP_H + .3))
    base = base.fuse([ridge(a, b, side, BUMP, ZB, .9) for a, b, q in BUMPS if q == side])
    for a, b, q in BUMPS:
        if q == side:
            lid = lid.cut(ridge(a - .4, b + .4, side, BUMP + .12, ZB + .05, 1.1))
# notch to open it, at the seam in the middle of the wire side
for y0, y1, x0, x1 in ((W - .9, W + 1, 20.5, 27.5),):
    lid = lid.cut(box(x0, x1, y0, y1, SEAM - 1, SEAM + 1.2))

# ---- press tabs: tongues in the side wall, each with a round button outside and a peg inside
BX, Z_BOOT, Z_RST = XR - 16.3, FLOOR + BH - 4.3, FLOOR + BH - 13.4
TX0, TR, SLIT, TT, REACH = XR - 29.7, 2.2, .6, 1.3, T - 3.2 - .3    # root, half height, slit, thickness, peg end


def cone_y(x, z, d0, d1, y0, y1):
    return Part.makeCone(d0 / 2, d1 / 2, y1 - y0, V(x, y0, z), V(0, 1, 0))


def tongue(zc, g, x0, y0, y1):
    """bar with a round end at the button, g bigger all round"""
    return box(x0, BX + .6, y0, y1, zc - TR - g, zc + TR + g).fuse(cyl_y(BX + .6, zc, 2 * (TR + g), y0, y1))


def tab(part, zc, strut):
    part = part.cut(tongue(zc, SLIT, TX0, -1, 3.4))
    t = tongue(zc, 0, TX0 - .5, 0, TT).fuse([cone_y(BX, zc, 3.2, 4.4, -.6, .01), cone_y(BX, zc, 4.4, 2.4, TT - .01, REACH)])
    # thin struts hold it up while printing; the first press breaks them
    za = zc + strut * (TR + SLIT / 2)
    t = t.fuse([box(x - .3, x + .3, .2, TT - .1, za - SLIT / 2 - .2, za + SLIT / 2 + .2) for x in (BX - 5, BX)])
    return part.fuse(t)


base, lid = tab(base, Z_RST, -1), tab(lid, Z_BOOT, 1)
# the light, with a flared rim
LX, LZ = XR - 15.6, FLOOR + BH - 8.9
base = base.cut(cyl_y(LX, LZ, 2.4, -1, WALL + .1)).cut(cone_y(LX, LZ, 3.4, 2.4, -.01, .6))


# ---- style
def text(txt, size, x, y, font="arialbd.ttf", right=False):
    """flat text on z=0, its left end at x, centred on y"""
    ws = Part.makeWireString(txt, "C:/Windows/Fonts/", font, size, 0)
    t = Part.makeCompound([Part.makeFace(ch, "Part::FaceMakerBullseye") for ch in ws if ch])
    q = t.BoundBox
    t.translate(V(x - (q.XMax if right else q.XMin), y - (q.YMin + q.YMax) / 2, 0))
    return t


def pixels(rows, pit, hole, cx, cy, z0, z1):
    n, m = len(rows[0]), len(rows)
    if hole < pit:
        return [box(cx + (i - (n - 1) / 2) * pit - hole / 2, cx + (i - (n - 1) / 2) * pit + hole / 2,
                    cy - (j - (m - 1) / 2) * pit - hole / 2, cy - (j - (m - 1) / 2) * pit + hole / 2, z0, z1)
                for j, w in enumerate(rows) for i, c in enumerate(w) if c == "X"]
    out = []                                # joined up: one bar per run, a hair taller so that corners meet
    for j, w in enumerate(rows):
        i = 0
        while i < n:
            k = i
            while k < n and w[k] == "X":
                k += 1
            if k > i:
                x, y = cx + (i - n / 2) * pit, cy - (j - (m - 1) / 2) * pit
                out.append(box(x - .03, x + (k - i) * pit + .03, y - pit / 2 - .03, y + pit / 2 + .03, z0, z1))
            i = max(k, i + 1)
    return out


CRAB = """..X.....X..
...X...X...
..XXXXXXX..
.XX.XXX.XX.
XXXXXXXXXXX
X.XXXXXXX.X
X.X.....X.X
...XX.XX...""".split()
SQUID = """...XX...
..XXXX..
.XXXXXX.
XX.XX.XX
XXXXXXXX
..X..X..
.X.XX.X.
X.X..X.X""".split()
OCTO = """....XXXX....
.XXXXXXXXXX.
XXXXXXXXXXXX
XXX..XX..XXX
XXXXXXXXXXXX
...XX..XX...
..XX.XX.XX..
XX........XX""".split()
CANNON = """......X......
.....XXX.....
.....XXX.....
.XXXXXXXXXXX.
XXXXXXXXXXXXX
XXXXXXXXXXXXX
XXXXXXXXXXXXX
XXXXXXXXXXXXX""".split()
CUT = .5


def engrave(s, tools):
    u = tools[0].fuse(tools[1:]) if len(tools) > 1 else tools[0]
    return s.cut(u)


def rrect(d, z0, z1):
    return vfillet(box(d, L - d, d, W - d, z0, z1), max(RAD - d, 1.2))


# top: frame line, names, a marching row, and a big crab (engraved: a through vent leaves walls too thin for a 0.4 mm nozzle)
lid = lid.cut(rrect(3.0, ZT - CUT, ZT + 1).cut(rrect(3.7, ZT - CUT - 1, ZT + 2)))
names = []
for txt, size, y in (("TAITO", 9.6, 26.0), ("MiSTer", 5.2, 16.8)):
    t = text(txt, size, 6.0, y, "ariblk.ttf"); t.translate(V(0, 0, ZT - CUT)); names.append(t.extrude(V(0, 0, 2)))
for n in names:
    lid = lid.cut(n)
# every printed feature >= 0.9 mm: two lines of a 0.4 mm nozzle
for rows, x in ((SQUID, 10.0), (CRAB, 22.5), (OCTO, 36.0)):
    lid = engrave(lid, pixels(rows, .9, .9, x, 8.3, ZT - CUT, ZT + 1))
lid = engrave(lid, pixels(CRAB, 1.0, 1.0, 36.6, 16.9, ZT - CUT, ZT + 1))
# bottom: a squid as the vent, and what it is
base = base.cut(Part.makeCompound(pixels(SQUID[::-1], 2.1, 1.2, 38.0, 21.5, -1, FLOOR + .1)))
for txt, size, y in (("TRACKBALL", 4.8, 7.2), ("+ SPINNER", 3.4, 13.6), ("USB ADAPTER", 2.6, 18.8), (VER, 2.6, 23.4)):
    t = text(txt, size, 6.0, -y); t.rotate(V(0, 0, 0), V(1, 0, 0), 180); t.translate(V(0, 0, CUT - .1))
    base = base.cut(t.extrude(V(0, 0, -2)))
# sides: three speed lines, stepped, and the tab names


def vline(x0, x1, z, side, d=.5):
    y, s = (0, 1) if side == 0 else (W, -1)
    p = [V(x0, y - s * .01, z - d), V(x0, y + s * d, z), V(x0, y - s * .01, z + d)]
    return Part.Face(Part.makePolygon(p + p[:1])).extrude(V(x1 - x0, 0, 0))


for k in range(3):
    base = base.cut(vline(6, 43.5 - 5 * k, 5 + 2 * k, 1))
for txt, zc in (("BOOT", Z_BOOT), ("RESET", Z_RST)):
    t = text(txt, 2.7, TX0 - 1.2, 0, right=True); t.rotate(V(0, 0, 0), V(1, 0, 0), 90); t.translate(V(0, .3, zc))
    t = t.extrude(V(0, -2, 0)); base, lid = base.cut(t), lid.cut(t)


# flared rims round both ports, shared by the two halves
def flare(x, dx, y0, y1, z0, z1, c):
    def ring(xx, g):
        q = [V(xx, y0 - g, z0 - g), V(xx, y1 + g, z0 - g), V(xx, y1 + g, z1 + g), V(xx, y0 - g, z1 + g)]
        return Part.makePolygon(q + q[:1])
    return Part.makeLoft([ring(x, c), ring(x + dx, 0)], True, True)


for f in (flare(-.01, 1.0, CY - SLW / 2, CY + SLW / 2, SLZ, SEAM, 1.0), flare(L + .01, -.5, CS0, CS1, CZ - 5.3, CZ + 5.3, .5)):
    base, lid = base.cut(f), lid.cut(f)

base, lid = base.removeSplitter(), lid.removeSplitter()
for n, s in (("base", base), ("lid", lid)):
    print(n, s.isValid(), len(s.Solids), "%.1f cm3" % (s.Volume / 1000), s.BoundBox)
    assert s.isValid() and len(s.Solids) == 1

# ---- stand-ins for the real parts
z = ZF
sock = box(-.4, NOSE, CY - SH_W / 2, CY + SH_W / 2, z + SH_UP, z + SH_UP + SH_T).fuse([
    box(NOSE, NOSE + 3, CY - BN_W / 2, CY + BN_W / 2, z, z + BN_T),
    Part.makeLoft([Part.makePolygon([V(x, CY - w, z), V(x, CY + w, z), V(x, CY + w, z + t), V(x, CY - w, z + t), V(x, CY - w, z)])
                   for x, w, t in ((NOSE + 3, BN_W / 2, BN_T), (NOSE + 9, BB_W / 2, BB_T))], True, True),
    box(NOSE + 9, NOSE + BB_L, CY - BB_W / 2, CY + BB_W / 2, z, z + BB_T)])
term = box(NOSE + BB_L, NOSE + BB_L + 8, CY - 8.3, CY + 8.3, z + 2, z + 13.5).fuse(
    box(NOSE + BB_L, NOSE + BB_L + 14.7, CY - 7.5, CY + 7, z + 5.5, z + 9))     # green header, then the jumper plugs
xb = XR - BL
pcb = box(xb, XR, T, T + BT, FLOOR, FLOOR + BH).fuse(box(XR - 6.3, XR + 1.2, T - CU, T, CZ - 4.8, CZ + 4.8))
hdr, pins, dup = [], [], []
for k in range(9):
    x = XR - 1.59 - 2.54 * k
    for j, zz in ((0, FLOOR + 1.38), (1, FLOOR + BH - 1.38)):
        hdr.append(box(x - 1.27, x + 1.27, T + BT, T + BT + 2.54, zz - 1.27, zz + 1.27))
        pins.append(box(x - .32, x + .32, T - 1.8, T + BT + 8.6, zz - .32, zz + .32))
        if (j == 1 and k < 2) or (j == 0 and k in (2, 3)):
            dup.append(box(x - 1.27, x + 1.27, T + BT + 2.54, T + BT + 16.6, zz - 1.27, zz + 1.27))
for k in range(5):
    zz = FLOOR + 3.92 + 2.54 * k
    hdr.append(box(xb + .1, xb + 2.64, T + BT, T + BT + 2.54, zz - 1.27, zz + 1.27))
    pins.append(box(xb + 1.05, xb + 1.7, T - 1.8, T + BT + 2.54 + 1.2, zz - .32, zz + .32))
btn = [box(XR - 18.3, XR - 14.3, T - 3.2, T, c - 1.6, c + 1.6) for c in (FLOOR + BH - 4.3, FLOOR + BH - 13.4)]
real = {"socket": sock, "terminal": term, "board": pcb, "header": Part.makeCompound(hdr),
        "pins": Part.makeCompound(pins), "plugs": Part.makeCompound(dup), "buttons": Part.makeCompound(btn),
        "cable plug": box(L + .05, L + 20, CYC - 4.5, CYC + 4.5, CZ - 7, CZ + 7)}
ks = list(real)
for i, n in enumerate(ks):
    for m in ks[i + 1:]:
        v = real[n].common(real[m]).Volume
        if v > .001 and {n, m} not in ({"header", "pins"}, {"board", "pins"}, {"plugs", "pins"}, {"board", "cable plug"}):
            print("CLASH parts", n, m, "%.2f" % v)
bad = 0
for n, s in real.items():
    for m, c in (("base", base), ("lid", lid)):
        v = s.common(c).Volume
        if v > .001:
            bad = 1
            print("CLASH", n, m, "%.2f" % v)
up = lid.copy(); up.translate(V(0, 0, .5))
print("snap holds %.2f mm3" % up.common(base).Volume)
print("base/lid overlap %.3f" % base.common(lid).Volume)
for a in ("terminal", "socket"):
    print("room socket side: %s to %s" % (a, ", ".join("%s %.2f" % (b, real[a].distToShape(real[b])[0]) for b in ("pins", "header", "plugs", "board"))))
print("room behind plugs %.1f, terminal to board %.1f" % (W - WALL - (T + BT + 16.6), xb - (NOSE + BB_L + 14.7)))
press = cone_y(BX, Z_BOOT, 4.4, 2.4, TT, REACH).fuse(cone_y(BX, Z_RST, 4.4, 2.4, TT, REACH)); press.translate(V(0, .7, 0))
print("press tabs reach the buttons: %.2f mm3, hit anything else: %.2f" % (
    press.common(real["buttons"]).Volume, sum(press.common(real[n]).Volume for n in ("board", "pins", "header"))))
# do the stops really hold? push each part and look for contact
for n, s, d in (("socket pulled out", sock, V(-1, 0, 0)), ("socket pushed in", sock, V(1.2, 0, 0)), ("socket up", sock, V(0, 0, 1)),
                ("board pushed in", real["board"], V(-1, 0, 0)), ("board pulled out", real["board"], V(1, 0, 0)),
                ("board sideways", real["header"], V(0, .6, 0)), ("board to the wall", real["pins"], V(0, -.6, 0))):
    q = s.copy(); q.translate(d)
    print("%-18s holds: %.2f mm3" % (n, q.common(base).Volume + q.common(lid).Volume))


for n in ("socket", "terminal", "board", "header", "pins", "plugs", "buttons"):
    hit = 0
    for up in (1, 3, 5, 8, 12, 16, 20):
        q = real[n].copy(); q.translate(V(0, 0, up)); hit = max(hit, q.common(base).Volume)
    print("drops in: %-9s %s" % (n, "ok" if hit < .001 else "BLOCKED %.2f" % hit))


def save(s, name):
    m = MeshPart.meshFromShape(Shape=s, LinearDeflection=.03, AngularDeflection=.3, Relative=False)
    assert m.isSolid() and not m.hasNonManifolds() and not m.hasSelfIntersections(), name
    m.write(os.path.join(OUT, name)); print(name, m.CountFacets, m.BoundBox)


pl = lid.copy(); pl.rotate(V(L / 2, W / 2, 0), V(1, 0, 0), 180); pl.translate(V(0, 0, -pl.BoundBox.ZMin))
save(base, "taitocase-%s-base.stl" % VER)
save(pl, "taitocase-%s-lid.stl" % VER)
cut = box(-1, BACK + 2.4, -1, W + 1, -1, 60)     # the socket end of both halves: tests the socket and the snap
fb, fl = base.common(cut).removeSplitter(), lid.common(cut).removeSplitter()
fl.rotate(V(L / 2, W / 2, 0), V(1, 0, 0), 180); fl.translate(V(0, W + 5, -fl.BoundBox.ZMin))
save(fb, "taitocase-%s-fit-base.stl" % VER)
save(fl, "taitocase-%s-fit-lid.stl" % VER)
Part.makeCompound([base, lid]).exportStep(os.path.join(OUT, "taitocase-%s.step" % VER))
# for the pictures only
P = os.environ.get("PREV")
if P:
    for n, s in list(real.items()) + [("base", base), ("lid", lid)]:
        MeshPart.meshFromShape(Shape=s, LinearDeflection=.05, AngularDeflection=.3).write(os.path.join(P, n.replace(" ", "_") + ".stl"))
