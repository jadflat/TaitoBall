"""TaitoBall control: ctl.py [status | watch SECONDS | ball N | spin N | boot]"""
import hid, struct, sys, time
BALL = [1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 20, 24, 32]
SPIN = [25, 50, 75, 100, 150, 200, 300, 400, 600]
def dev():
    p = [d for d in hid.enumerate(0x1209, 1) if d['usage_page'] == 0xFF42]
    if not p: sys.exit('TaitoBall not found')
    h = hid.device(); h.open_path(p[0]['path']); return h
def get(h):
    b = bytes(h.get_feature_report(0, 64))[1:]
    x, y, w, ox, oy, ow, n, lost, v, p = struct.unpack_from('<6i2I2H', b, 12)
    return dict(ver=b[:8].split(b'\0')[0].decode(), taito=bool(b[8]), ball='x%d' % BALL[b[9]], spin='%d%%' % SPIN[b[10]],
                save=struct.unpack('b', b[11:12])[0], in_=(x, y, w), out=(ox, oy, ow), reports=n, lost=lost,
                seen='%04x:%04x' % (v, p), last=b[48:53].hex(' '))
h = dev(); a = sys.argv[1:] or ['status']
send = lambda c, v: h.send_feature_report(bytes([0, ord(c), v]) + bytes(61))
if a[0] == 'ball': send('B', BALL.index(int(a[1]))); print(get(h))
elif a[0] == 'spin': send('S', SPIN.index(int(a[1]))); print(get(h))
elif a[0] == 'boot': send('R', ord('B'))
elif a[0] == 'wire': send('W', int(a[1]))   # 0-3 = 2/4/8/12 mA, +4 = fast edges, +8 = 240 MHz (default 15)
elif a[0] == 'diag':
    def d():
        send('D', 0); b = bytes(h.get_feature_report(0, 64))[1:]
        return struct.unpack_from('<8I', b), (b[32:44].hex(' '), 'conn/susp/fs/init', list(b[44:48]), 'frame', *struct.unpack_from('<I', b, 48), 'lines 00,D+,D-,11', list(b[52:56]), 'mount/unmount', list(b[56:58]), 'ctl set ok/bad in ok/bad', list(b[58:62]))
    p = d()[0]; time.sleep(float(a[1]) if len(a) > 1 else 3); q, bad = d()
    print({k: q[i] - p[i] for i, k in enumerate('polls ok toggle nak stall silent bad'.split())}, 'interval/ls/pre %x' % q[7], 'last bad', bad)
elif a[0] == 'watch':
    end = time.time() + float(a[1]); last = None
    while time.time() < end:
        g = get(h)
        if g != last: print('%.1f' % (end - time.time()), g, flush=True); last = g
        time.sleep(.25)
else: print(get(h))
