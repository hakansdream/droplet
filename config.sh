# ---------------------------------------------------------------------------
# 3D droplet formation in a T-junction (water in oil) - OpenFOAM 14
# All scripts read their settings from this file.
# Everything here is a PROPOSAL until Hakan approves it.
# ---------------------------------------------------------------------------

NPROCS=4                      # CPU cores for each run
EXPECTED_VERSION=14           # OpenFOAM Foundation version the case is written for
FOAM_SOLVER="incompressibleVoF"

# Geometry [micrometre]: square channels, W x W cross-section.
# Half the depth is simulated (symmetry plane at mid-depth).
W_UM=100                      # channel width = depth
L_UP_UM=300                   # main channel upstream of the junction
L_DOWN_UM=1200                # main channel downstream of the junction
L_SIDE_UM=300                 # side (water) channel

# Fluids (SI units)
SIGMA=0.02                    # interfacial tension [N/m]
MU_OIL=5e-3                   # continuous phase viscosity [Pa s]
RHO_OIL=850                   # [kg/m3]
MU_WATER=1e-3                 # dispersed phase viscosity [Pa s]
RHO_WATER=1000                # [kg/m3]
CONTACT_ANGLE_DEG=180         # water on the walls: 180 = fully non-wetting (150 let water stick to the top wall after ~5 ms, run of 17-18 Oct 2026)

# Cases: name, capillary number Ca = MU_OIL*Uc/SIGMA, flow-rate ratio Q = Qwater/Qoil
CASES="
squeeze_Q0.5   0.01   0.5
squeeze_Q1.0   0.01   1.0
drip_Q1.0      0.03   1.0
"

# Mesh levels: number of cells across the channel width
MESH_LEVELS="20 28"           # 20 = first full result, 28 = higher fidelity

# Run-time estimate (used only by scripts/estimate.py)
N_DROPLETS=4                  # droplets to simulate after one start-up period
ALPHA_V=0.5                   # droplet volume V/W^3 = 1 + ALPHA_V*Q; MEASURED 18 Oct 2026 in squeeze_Q1.0_n20 (V/W^3 = 1.5, period 3.75 ms, L/W = 2.25)
US_PER_CELL_STEP=24                   # MEASURED 17 Oct 2026: smoke test squeeze_Q1.0_n20, 76 k cells, 4 cores, GAMG p_rgh 0.575 s/step wall (PCG was 1.43 s/step = 60)
PARALLEL_EFF=0.8
