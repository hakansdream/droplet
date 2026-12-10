#!/usr/bin/env python3
"""
Track droplets along the main-channel centreline of a finished (reconstructed) case.

  python3 scripts/dropletTrack.py cases/<case> [config.sh]

Samples alpha.water on the line y = W/2, z = W/2 (symmetry plane) with
foamPostProcess (only if not done yet), then prints per frame the water
slugs downstream of the junction, the pinch-off times, droplet lengths,
the period, and whether water touches the top wall downstream.
OpenFOAM 14 must be sourced.
"""
import glob
import os
import re
import subprocess
import sys

case = sys.argv[1].rstrip("/")
cfg = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config.sh")
txt = open(cfg).read()


def get(key):
    return float(re.search(r"^%s=(\S+)" % key, txt, re.M).group(1))


W, Lu, Ld = get("W_UM") * 1e-6, get("L_UP_UM") * 1e-6, get("L_DOWN_UM") * 1e-6
eps = 1e-9


def sample(name, start, end, n, axis):
    out = os.path.join(case, "postProcessing", name)
    if not os.path.isdir(out):
        f = "graphUniform(name=%s, start=(%g %g %g), end=(%g %g %g), nPoints=%d, fields=(alpha.water), axis=%s)" \
            % ((name,) + start + end + (n, axis))
        subprocess.run(["foamPostProcess", "-case", case, "-func", f],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    res = []
    for d in sorted(os.listdir(out), key=float):
        p = os.path.join(out, d, "line.xy")
        if os.path.exists(p):
            res.append((float(d), [tuple(map(float, l.split()[:2])) for l in open(p)
                                   if l.strip() and not l.startswith("#")]))
    return res


H = W / 2 - eps
line = sample("centreline", (-Lu + 1e-6, W / 2, H), (W + Ld - 1e-6, W / 2, H),
              int((Lu + W + Ld) / 2.5e-6), "x")
# just below the top wall of the downstream channel
wall = sample("topWall", (W + 50e-6, W - 1.5e-6, H), (W + Ld - 1e-6, W - 1.5e-6, H),
              int((Ld - 50e-6) / 2.5e-6), "x")

frames = []
for t, pts in line:
    segs, inside = [], False
    for x, a in pts:
        if x <= W:
            continue
        if a > 0.5 and not inside:
            inside, s = True, x
        elif a <= 0.5 and inside:
            inside = False
            segs.append((s, x))
    if inside:
        segs.append((s, pts[-1][0]))
    attached = bool(segs) and segs[0][0] < W + 15e-6
    frames.append((t, segs, attached))

wet = {t: sum(1 for x, a in pts if a > 0.5) / len(pts) for t, pts in wall}

print("case: %s" % case)
print("  t[ms]  slugs  attached  top-wall wet  slugs [um]")
for t, segs, att in frames:
    print("  %6.3f  %4d   %-8s  %5.0f %%     %s" % (
        t * 1e3, len(segs), "yes" if att else "no", 100 * wet.get(t, 0),
        " ".join("%.0f-%.0f" % (a * 1e6, b * 1e6) for a, b in segs)))

# A pinch-off shows as one more detached slug than in the previous frame
# (the thread can grow back within one frame, so "attached" alone misses it).
# Slugs leaving through the outlet lower the count and are not counted.
pinch, lengths = [], []
for (t0, s0, a0), (t1, s1, a1) in zip(frames, frames[1:]):
    if len(s1) - a1 > len(s0) - a0:      # more detached slugs than before
        pinch.append(t1)
        a, b = s1[1] if a1 and len(s1) > 1 else s1[0]   # the newest detached droplet
        lengths.append((b - a) / W)
print("\npinch-off frames: %d   at t [ms] = %s" % (len(pinch), " ".join("%.2f" % (t * 1e3) for t in pinch)))
if len(pinch) > 2:
    gaps = [b - a for a, b in zip(pinch[1:], pinch[2:])]   # skip the start-up droplet
    print("period (after the first droplet): %.2f ms (min %.2f, max %.2f)"
          % (1e3 * sum(gaps) / len(gaps), 1e3 * min(gaps), 1e3 * max(gaps)))
if lengths:
    print("droplet length L/W right after pinch-off: %s" % " ".join("%.2f" % l for l in lengths))
late = [wet[t] for t in sorted(wet) if t > 0.5 * frames[-1][0]]
if late:
    print("top wall wet downstream (second half of the run): %.0f %% of the line on average"
          % (100 * sum(late) / len(late)))
