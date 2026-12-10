#!/usr/bin/env python3
"""
Print the planned cases with their key numbers and a run-time estimate.
Reads config.sh (KEY=value lines), runs nothing.

  python3 scripts/estimate.py [config.sh] [--us-per-cell 10]

The time estimate uses US_PER_CELL_STEP from config.sh. That number is a guess
until the smoke test has measured the real speed on this PC.
"""
import math
import re
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
cfg_path = args[0] if args else "config.sh"
txt = open(cfg_path).read()


def get(key, cast=float):
    m = re.search(r'^%s=("([^"]*)"|(\S+))' % re.escape(key), txt, re.M)
    if not m:
        sys.exit("ERROR: %s not found in %s" % (key, cfg_path))
    raw = m.group(2) if m.group(2) is not None else m.group(3)
    return cast(raw.strip())


m = re.search(r'^CASES="(.*?)"', txt, re.M | re.S)
if not m:
    sys.exit("ERROR: CASES not found in %s" % cfg_path)
cases = []
for line in m.group(1).splitlines():
    line = line.split("#")[0].strip()
    if line:
        name, ca, q = line.split()
        cases.append((name, float(ca), float(q)))

levels = [int(v) for v in re.search(r'^MESH_LEVELS="([^"]*)"', txt, re.M).group(1).split()]

W = get("W_UM") * 1e-6
L_main = (get("L_UP_UM") + get("L_DOWN_UM")) * 1e-6
L_side = get("L_SIDE_UM") * 1e-6
sigma, mu_c, rho_c = get("SIGMA"), get("MU_OIL"), get("RHO_OIL")
rho_d = get("RHO_WATER")
n_drop, alpha_v = get("N_DROPLETS"), get("ALPHA_V")
nprocs, eff = get("NPROCS"), get("PARALLEL_EFF")
us = get("US_PER_CELL_STEP")
for i, a in enumerate(sys.argv):
    if a == "--us-per-cell":
        us = float(sys.argv[i + 1])

rho_avg = 0.5 * (rho_c + rho_d)
oh = mu_c / math.sqrt(rho_c * sigma * W)
print("Oil Ohnesorge number (on W): %.2f" % oh)
print("Time estimate uses %.1f us per cell per step per core (%s)\n"
      % (us, "guess" if us == get("US_PER_CELL_STEP") else "your value"))

print("Inlet speeds (square channels, same cross-section: U_water = Q * U_oil)")
for name, ca, q in cases:
    uc = ca * sigma / mu_c
    re = rho_c * uc * W / mu_c
    print("  %-14s Ca=%-6g Q=%-4g U_oil=%6.1f mm/s  U_water=%6.1f mm/s  Re=%.2f"
          % (name, ca, q, uc * 1e3, q * uc * 1e3, re))

for n in levels:
    dx = W / n
    cells = (L_main / dx + L_side / dx) * (W / dx) * (W / 2 / dx)   # half-depth domain
    dt_s = math.sqrt(rho_avg * dx ** 3 / (2 * math.pi * sigma))      # capillary limit
    sec_step = cells * us * 1e-6 / (nprocs * eff)
    print("\n%d cells across W (dx = %.2f um): %.0f k cells, capillary dt = %.0f ns, ~%.2f s/step"
          % (n, dx * 1e6, cells / 1e3, dt_s * 1e9, sec_step))
    total = 0.0
    for name, ca, q in cases:
        uc = ca * sigma / mu_c
        dt_c = 0.25 * dx / (2 * uc)                      # Courant 0.25 at twice the mean speed
        dt = min(dt_s, dt_c)
        period = (1 + alpha_v * q) * W / (q * uc)
        t_sim = (1 + n_drop) * period
        steps = t_sim / dt
        hours = steps * sec_step / 3600
        total += hours
        print("   %-14s period ~%5.1f ms  simulate %5.1f ms  ~%8s steps  ~%5.1f h"
              % (name, period * 1e3, t_sim * 1e3, "{:,.0f}".format(steps), hours))
    print("   all cases at this level: ~%.1f h" % total)
