"""Case for the Taito trackball adapter, v1. Run: FreeCADCmd mkcase.py -> STL + STEP.
X = socket end (0) to USB-C end, Y = button side (0) to wire side, Z = up. mm.
The Zero stands on its long edge, 5V row up, buttons facing the Y=0 wall."""
import os, math
import FreeCAD, Part, MeshPart
from FreeCAD import Vector as V

OUT = os.path.dirname(os.path.abspath(__file__))
VER = "v1"
L, W, WALL, FLOOR = 84.0, 34.0, 2.0, 2.0
TOP = 20.3                       # underside of the lid
LID = 2.0
CY = W / 2                       # socket centre line
# socket, measured from the ruler photos (flat face down, label up)
NOSE = 8.0                       # front block = length of the metal shell, 8.4
ZF = 4.5                         # flat face of the black body sits here
SH_W, SH_T, SH_UP = 13.2, 5.7, 2.4     # shell width, thickness, height above the flat face
BB_L, BB_W, BB_T = 14.1, 19.8, 13.2    # black body
BN_W, BN_T = 15.6, 10.0                # its narrow front part
BACK = NOSE + BB_L + 0.5         # stop behind the black body
# Zero, from Waveshare's STEP and drawing
XR = 82.7                        # USB-C edge of the board
BL, BH, BT = 23.5, 18.0, 1.1
T = 6.7                          # component face of the board
CU = 3.25                        # USB-C shell height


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


outer = chamfer_z(vfillet(box(0, L, 0, W, 0, TOP), 3.0), 0, 0.6)

# ---- base
base = outer
# wire and board bay
base = base.cut(box(BACK + 2.4, XR + .1, WALL, W - WALL, FLOOR, 60))
# black body pocket, narrow front guides, then the throat between the rear stops
h = BB_W / 2 + .4
base = base.cut(box(NOSE + 2.4, BACK, CY - h, CY + h, ZF, 60))
h = BN_W / 2 + .45
base = base.cut(box(NOSE, NOSE + 3, CY - h, CY + h, ZF, 60))
base = base.cut(box(BACK - 1, BACK + 3, CY - 8.8, CY + 8.8, ZF + 1.2, 60))
# shell slot, open at the top (the lid closes it)
SLW = SH_W + .9
SLZ = ZF + SH_UP - .5
base = base.cut(box(-1, NOSE + 1, CY - SLW / 2, CY + SLW / 2, SLZ, 60))
# board: rail pads on the button side, stop at the end, lips behind the yellow plastic
PX0, PX1 = XR - 20.5, XR - 12.0           # free pins 5..8, no plugs there
PADY = T - 2.1                            # solder tips stand about 1.8 proud
LIPY = T + BT + 2.54 + .3
STOPX = XR - BL - .3
base = base.fuse([box(PX0, PX1, WALL - .5, PADY, FLOOR - .5, FLOOR + 2.4),
                  box(PX0, PX1, LIPY, LIPY + 2.0, FLOOR - .5, FLOOR + .85),
                  box(STOPX - 2.6, STOPX, WALL - .5, T + BT + 2.4, FLOOR - .5, TOP)])
# USB-C: the socket's 1.2 mm overhang fills this slot, so a cable plug of any size stays outside.
# Open at the top so the board drops in; a tongue on the lid closes it.
CZ, CYC = FLOOR + BH - 8.94, T - CU / 2
CS0, CS1 = T - CU - .4, T + .3
base = base.cut(box(XR - .5, L + 1, CS0, CS1, CZ - 5.3, 60))
# light, BOOT and RESET (bottom to top: RESET, light, BOOT)
LX = XR - 15.6
base = base.cut(cyl_y(LX, FLOOR + BH - 8.9, 4.0, -1, WALL + .1))
for up in (FLOOR + BH - 4.3, FLOOR + BH - 13.4):
    base = base.cut(cyl_y(XR - 16.3, up, 2.4, -1, WALL + .1))
# vents in the floor
VX = [60, 64, 68, 72, 76]
for x in VX:
    base = base.cut(slot(x, 14, 28, -1, FLOOR + 1))

# ---- lid
lid = chamfer_z(vfillet(box(0, L, 0, W, TOP, TOP + LID), 3.0), TOP + LID, 0.6)
add = [box(0, NOSE, CY - SLW / 2 + .2, CY + SLW / 2 - .2, ZF + SH_UP + SH_T + .5, TOP + .5),         # over the shell
       box(NOSE + .2, NOSE + 3, CY - 5, CY + 5, ZF + BN_T + .4, TOP + .5),                   # over the narrow part
       box(NOSE + 9.5, BACK - .4, CY - 8, CY + 8, ZF + BB_T + .3, TOP + .5),                   # over the wide part
       box(XR + .2, L, CS0 + .2, CS1 - .2, CZ + 5.3, TOP + .5),                              # over the USB-C
       box(PX0, PX1, WALL + .2, PADY, TOP - 2.6, TOP + .5),
       box(PX0, PX1, LIPY, LIPY + 2.0, TOP - 1.15, TOP + .5)]
# snap tongues: (x0, x1, wall side)
SNAPS = [(11, 20, 0), (11, 20, 1), (31, 47, 0), (56, 74, 1)]
TT, TL, BUMP = 1.4, 5.5, .45


def ridge(x0, x1, side, out, zc, half):
    """triangular bar on the wall plane, pointing out of the case"""
    y, s = (WALL, -1) if side == 0 else (W - WALL, 1)
    pts = [V(x0, y - s * .3, zc - half), V(x0, y + s * out, zc), V(x0, y - s * .3, zc + half)]
    return Part.Face(Part.makePolygon(pts + pts[:1])).extrude(V(x1 - x0, 0, 0))


for x0, x1, side in SNAPS:
    y0, y1 = (WALL + .15, WALL + .15 + TT) if side == 0 else (W - WALL - .15 - TT, W - WALL - .15)
    add += [box(x0, x1, y0, y1, TOP - TL, TOP + .5), ridge(x0, x1, side, BUMP - .15, TOP - 4.0, 1.0)]
    if x0 < BACK:                                        # the front is solid there: pocket, with room to flex
        p0, p1 = (WALL, WALL + TT + 1.0) if side == 0 else (W - WALL - TT - 1.0, W - WALL)
        base = base.cut(box(x0 - .4, x1 + .4, p0, p1, TOP - TL - .5, 60))
    base = base.cut(ridge(x0 - .4, x1 + .4, side, BUMP + .1, TOP - 4.0, 1.25))
lid = lid.fuse(add)
for x in VX:
    lid = lid.cut(slot(x, 15, 27, TOP - .1, TOP + 5))
try:
    ws = Part.makeWireString("TAITO  MiSTer", "C:/Windows/Fonts/", "arialbd.ttf", 5.0, 0)
    faces = []
    for ch in ws:
        if ch:
            f = Part.makeFace(ch, "Part::FaceMakerBullseye")
            faces.append(f)
    t = Part.makeCompound(faces)
    bb = t.BoundBox
    t.translate(V(6 - bb.XMin, CY - (bb.YMin + bb.YMax) / 2, TOP + LID - .4))
    lid = lid.cut(t.extrude(V(0, 0, 2)))
except Exception as e:
    print("text skipped", e)
# finger nail notch to open it
base = base.cut(box(L - .9, L + 1, CY + 2, CY + 12, TOP - 1.2, TOP + 1))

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
term = box(NOSE + BB_L, NOSE + BB_L + 14.7, CY - 8.3, CY + 8.3, z + 2, z + 13.5)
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
    pins.append(box(xb + 1.05, xb + 1.7, T - 1.8, T + BT + 8.6, zz - .32, zz + .32))
btn = [box(XR - 18.3, XR - 14.3, T - 3.2, T, c - 1.6, c + 1.6) for c in (FLOOR + BH - 4.3, FLOOR + BH - 13.4)]
real = {"socket": sock, "terminal": term, "board": pcb, "header": Part.makeCompound(hdr),
        "pins": Part.makeCompound(pins), "plugs": Part.makeCompound(dup), "buttons": Part.makeCompound(btn),
        "cable plug": box(L + .05, L + 20, CYC - 4.5, CYC + 4.5, CZ - 7, CZ + 7)}
bad = 0
for n, s in real.items():
    for m, c in (("base", base), ("lid", lid)):
        v = s.common(c).Volume
        if v > .001:
            bad = 1
            print("CLASH", n, m, "%.2f" % v)
print("base/lid overlap %.3f" % base.common(lid).Volume)
print("room behind plugs %.1f, terminal to board %.1f" % (W - WALL - (T + BT + 16.6), xb - (NOSE + BB_L + 14.7)))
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
fit = base.common(box(-1, BACK + 2.4, -1, W + 1, -1, 60)).removeSplitter()
save(fit, "taitocase-%s-fit.stl" % VER)
Part.makeCompound([base, lid]).exportStep(os.path.join(OUT, "taitocase-%s.step" % VER))
# for the pictures only
P = os.environ.get("PREV")
if P:
    for n, s in list(real.items()) + [("base", base), ("lid", lid)]:
        MeshPart.meshFromShape(Shape=s, LinearDeflection=.05, AngularDeflection=.3).write(os.path.join(P, n.replace(" ", "_") + ".stl"))
