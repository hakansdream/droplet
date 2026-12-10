# Results so far (20 cells across W, OpenFOAM 14, incompressibleVoF)

Droplet numbers from `scripts/dropletTrack.py` (centreline y = W/2 on the
symmetry plane; full output in `cases/<case>/dropletTrack.txt`).
W = 100 µm, oil 5 mPa s, water 1 mPa s, sigma = 0.02 N/m, contact angle 180°.

| Case | Ca | Q | Regime seen | Period | L/W after pinch-off | V/W³ = Q_w·T/W³ | Run time |
|---|---|---|---|---|---|---|---|
| squeeze_Q0.5_n20 | 0.01 | 0.5 | regular droplets, 5 pinch-offs | 5.83 ms (5.62–5.94) | 1.80–1.90 | 1.17 | 3 h 51 min |
| squeeze_Q1.0_n20 | 0.01 | 1.0 | regular droplets | 3.75 ms | 2.23–2.38 | 1.50 | 3 h 49 min |
| drip_Q1.0_n20 | 0.03 | 1.0 | 3 droplets, then steady parallel flow after ~4.7 ms | 1.4–2.0 ms (growing) | 1.8–2.5 | – | 1 h 18 min |
| drip_Q1.0_n20_theta150 | 0.03 | 1.0 | 5 droplets, then water sticks to the top wall | 1.25–1.46 ms | 1.7–3.0 | – | 1 h 21 min |

Squeezing scaling (Garstecki, L/W = 1 + αQ): from the two squeeze cases
L/W ≈ 1.35 + 0.9·Q, i.e. α ≈ 0.9 with a slightly larger intercept than 1.

Run speed: 0.42–0.58 s per step on 4 cores with GAMG for p_rgh
(`US_PER_CELL_STEP=24` in config.sh). `ALPHA_V=0.5` from squeeze_Q1.0_n20.

Open points
- drip_Q1.0 (Ca = 0.03, Q = 1) turns into parallel flow; squeeze cases on the
  same mesh pinch off cleanly, so this is most likely the flow regime, not
  the mesh. A finer mesh (n28) would confirm it.
- No mesh-convergence check yet (n28 cases not run).
