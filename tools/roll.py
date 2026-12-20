"""Measure rolls: fastest counts per second over 1/20 s windows, from the running totals."""
import sys, time, runpy
sys.argv = ['ctl.py', 'status']; g = runpy.run_path('tools/ctl.py'); h, get = g['h'], g['get']
b = get(h)['in_']; w = time.time()
while get(h)['in_'] == b and time.time() - w < 540: time.sleep(.02)
t0 = time.time(); L = []
while time.time() - t0 < 20:
    s = get(h); L.append((time.time(), *s['in_'], *s['out'], s['reports'])); time.sleep(.01)
def best(i):
    r = []
    j = 0
    for k in range(len(L)):
        while L[k][0] - L[j][0] > .05: j += 1
        if L[k][0] > L[j][0]: r.append(abs(L[k][i] - L[j][i]) / max(.05, L[k][0] - L[j][0]))
    r.sort(); return 'max %d, 99%% %d, 95%% %d' % (r[-1], r[int(len(r) * .99)], r[int(len(r) * .95)])
for i, n in enumerate(['ball x', 'ball y', 'spin', 'sent x', 'sent y', 'sent spin']): print(n, best(i + 1), 'counts/s')
print('samples', len(L), 'reports/s', (L[-1][7] - L[0][7]) / 20)
