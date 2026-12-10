# 3D droplet formation in a microfluidic T-junction — OpenFOAM 14

Water droplets pinch off from a side channel into a flowing oil stream
(volume-of-fluid, `foamRun -solver incompressibleVoF`). Square channels
100 x 100 µm, half the depth simulated (symmetry plane), three cases
(squeezing Q = 0.5 and 1.0, dripping Q = 1.0), two mesh levels.

**Status: the n20 runs are complete (results in [RESULTS.md](RESULTS.md)); the n28 mesh-convergence runs have not been run yet.** The dictionaries
follow the v14 tutorial `incompressibleVoF/capillaryRise` (laminar VoF,
`contactAngle` wall condition). Meshes pass `checkMesh`, and all
dictionaries are read without errors by `foamPostProcess -solver incompressibleVoF`.

## Preflight (safe, does not start the solver)

```bash
source /opt/openfoam14/etc/bashrc     # path may differ: ls /opt/openfoam*
cd droplet_tjunction_3d
chmod +x Allcheck
./Allcheck --collect                  # checks + writes preflight_report.txt
```

## Write and mesh the cases (no solver)

```bash
python3 scripts/makeCase.py config.sh        # writes cases/<name>_n<N>/
cases/squeeze_Q1.0_n20/Allrun mesh           # blockMesh + checkMesh only
```

`./Allrun` without `mesh` runs the whole case (decomposePar, foamRun on
NPROCS cores, reconstructPar). Start it only after approval, inside tmux.

## Animations

```bash
pvbatch scripts/render.py cases/squeeze_Q1.0_n20 cases/squeeze_Q1.0_n20/frames "squeeze Ca=0.01 Q=1.0"
python3 scripts/makeGif.py cases/squeeze_Q1.0_n20/frames animations/squeeze_Q1.0_n20.gif
```

## Files

```
config.sh             all settings (geometry, fluids, cases, mesh levels)
Allcheck              preflight check; --collect writes preflight_report.txt
scripts/estimate.py   case numbers and run-time estimate (reads config.sh)
scripts/makeCase.py   writes the OpenFOAM case folders from config.sh
scripts/dropletTrack.py  counts droplets along the centreline -> cases/<case>/dropletTrack.txt
scripts/render.py     pvbatch: water interface frames -> cases/<case>/frames/
scripts/makeGif.py    frames -> animations/<case>.gif (Pillow, no ffmpeg)
cases/                generated cases (regenerate after editing config.sh)
animations/           shareable GIFs and comparison image
RESULTS.md            droplet numbers of the finished runs
```
