"""Try each wire setting twice; print how the controller behaved."""
import subprocess, sys, time
def ctl(*a): return subprocess.run([sys.executable, 'tools/ctl.py', *a], capture_output=True, text=True).stdout.strip()
for rnd in range(2):
    for w in [7, 5, 4, 3, 1, 0, 15, 13, 12, 11, 9, 8]:
        ctl('wire', str(w)); time.sleep(7)
        d = ctl('diag', '2')
        print('%dMHz %dmA %s' % (240 if w & 8 else 120, [2, 4, 8, 12][w & 3], 'fast' if w & 4 else 'slow'), d.split('interval')[0], d.split('mount/unmount')[-1], flush=True)
