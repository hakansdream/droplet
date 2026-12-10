#!/usr/bin/env python3
"""
Write one OpenFOAM 14 case folder per (case, mesh level) from config.sh.
Dictionaries follow the v14 tutorial incompressibleVoF/capillaryRise
(laminar VoF, contact angle on the walls). Runs nothing.

  python3 scripts/makeCase.py [config.sh] [--only NAME] [--level N]

Creates cases/<name>_n<N>/ with 0/, constant/, system/ and an Allrun.

Geometry (x along the main channel, y up the side channel, z depth):
  main channel  x = -L_UP .. W + L_DOWN,  y = 0 .. W
  side channel  x = 0 .. W,               y = W .. W + L_SIDE
  half depth    z = 0 (wall) .. W/2 (symmetry plane)
"""
import math
import os
import re
import sys

args = [a for a in sys.argv[1:] if not a.startswith("--")]
cfg_path = args[0] if args else "config.sh"
txt = open(cfg_path).read()
root = os.path.dirname(os.path.abspath(cfg_path))


def opt(name):
    for i, a in enumerate(sys.argv):
        if a == name:
            return sys.argv[i + 1]
    return None


def get(key, cast=float):
    m = re.search(r'^%s=("([^"]*)"|(\S+))' % re.escape(key), txt, re.M)
    if not m:
        sys.exit("ERROR: %s not found in %s" % (key, cfg_path))
    raw = m.group(2) if m.group(2) is not None else m.group(3)
    return cast(raw.strip())


m = re.search(r'^CASES="(.*?)"', txt, re.M | re.S)
cases = []
for line in m.group(1).splitlines():
    line = line.split("#")[0].strip()
    if line:
        name, ca, q = line.split()
        cases.append((name, float(ca), float(q)))
levels = [int(v) for v in get("MESH_LEVELS", str).split()]
if opt("--only"):
    cases = [c for c in cases if c[0] == opt("--only")]
if opt("--level"):
    levels = [int(opt("--level"))]

W, Lu, Ld, Ls = (get(k) for k in ("W_UM", "L_UP_UM", "L_DOWN_UM", "L_SIDE_UM"))
sigma = get("SIGMA")
mu_c, rho_c = get("MU_OIL"), get("RHO_OIL")
mu_d, rho_d = get("MU_WATER"), get("RHO_WATER")
theta = get("CONTACT_ANGLE_DEG")
n_drop, alpha_v = get("N_DROPLETS"), get("ALPHA_V")
nprocs = get("NPROCS", int)
solver = get("FOAM_SOLVER", str)

HEADER = """/*--------------------------------*- C++ -*----------------------------------*\\
  =========                 |
  \\\\      /  F ield         | OpenFOAM: The Open Source CFD Toolbox
   \\\\    /   O peration     | Website:  https://openfoam.org
    \\\\  /    A nd           | Version:  14
     \\\\/     M anipulation  |
\\*---------------------------------------------------------------------------*/
FoamFile
{
    format      ascii;
    class       %s;
    location    "%s";
    object      %s;
}
// * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * //

"""
FOOTER = "\n// ************************************************************************* //\n"


def write(case, rel, cls, body):
    path = os.path.join(case, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    folder, obj = os.path.split(rel)
    with open(path, "w") as f:
        f.write(HEADER % (cls, folder, obj) + body.strip("\n") + "\n" + FOOTER)


def g(v):
    return "%.6g" % v


def block_mesh(n):
    nz = n // 2
    nu, nd, ns = round(Lu / W * n), round(Ld / W * n), round(Ls / W * n)
    xs, ys, H = (-Lu, 0, W, W + Ld), (0, W, W + Ls), W / 2
    pts = [(x, 0) for x in xs] + [(x, W) for x in xs] + [(0, W + Ls), (W, W + Ls)]
    verts = "\n".join("    (%s %s %s)" % (g(x), g(y), g(z))
                      for z in (0, H) for x, y in pts)
    t = 10  # offset of the z = W/2 layer
    def f(*v):
        return "(" + " ".join(str(i) for i in v) + ")"
    body = """units [um];

// cells: %d across W, %d across the half depth
vertices
(
%s
);

blocks
(
    hex (0 1 5 4 10 11 15 14) (%d %d %d) simpleGrading (1 1 1)   // upstream
    hex (1 2 6 5 11 12 16 15) (%d %d %d) simpleGrading (1 1 1)   // junction
    hex (2 3 7 6 12 13 17 16) (%d %d %d) simpleGrading (1 1 1)   // downstream
    hex (5 6 9 8 15 16 19 18) (%d %d %d) simpleGrading (1 1 1)   // side channel
);

boundary
(
    inletOil
    {
        type patch;
        faces ( (0 10 14 4) );
    }
    inletWater
    {
        type patch;
        faces ( (8 18 19 9) );
    }
    outlet
    {
        type patch;
        faces ( (3 7 17 13) );
    }
    symmetry
    {
        type symmetryPlane;
        faces
        (
            (10 11 15 14) (11 12 16 15) (12 13 17 16) (15 16 19 18)
        );
    }
    walls
    {
        type wall;
        faces
        (
            (0 4 5 1) (1 5 6 2) (2 6 7 3) (5 8 9 6)
            (0 1 11 10) (1 2 12 11) (2 3 13 12)
            (4 14 15 5) (6 16 17 7)
            (5 15 18 8) (6 9 19 16)
        );
    }
);
""" % (n, nz, verts, nu, n, nz, n, n, nz, nd, n, nz, n, ns, nz)
    cells = (nu + n + nd) * n * nz + n * ns * nz
    return body, cells


def make(name, ca, q, n):
    case = os.path.join(root, "cases", "%s_n%d" % (name, n))
    uc = ca * sigma / mu_c
    ud = q * uc                                   # same cross-section
    dx = W * 1e-6 / n
    rho_avg = 0.5 * (rho_c + rho_d)
    dt_cap = math.sqrt(rho_avg * dx ** 3 / (2 * math.pi * sigma))
    period = (1 + alpha_v * q) * W * 1e-6 / (q * uc)
    t_end = (1 + n_drop) * period
    bmd, cells = block_mesh(n)

    write(case, "system/blockMeshDict", "dictionary", bmd)

    write(case, "system/controlDict", "dictionary", """
solver          %s;

startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         %s;        // (1 + %d droplets) x estimated period %s s

deltaT          1e-8;
adjustTimeStep  yes;
maxCo           0.25;
maxAlphaCo      0.25;
maxDeltaT       %s;        // capillary time-step limit for dx = %s m

writeControl    adjustableRunTime;
writeInterval   %s;        // about 20 frames per droplet period
purgeWrite      0;
writeFormat     binary;
writePrecision  6;
writeCompression off;
timeFormat      general;
timePrecision   8;
runTimeModifiable yes;
""" % (solver, g(t_end), int(n_drop), g(period), g(dt_cap), g(dx), g(period / 20)))

    write(case, "system/fvSchemes", "dictionary", """
ddtSchemes
{
    default         Euler;
}

gradSchemes
{
    default         Gauss linear;
}

divSchemes
{
    div(rhoPhi,U)   Gauss linearUpwind grad(U);
    div(phi,alpha)  Gauss interfaceCompression vanLeer 1;
    div(((rho*nuEff)*dev2(T(grad(U))))) Gauss linear;
}

laplacianSchemes
{
    default         Gauss linear corrected;
}

interpolationSchemes
{
    default         linear;
}

snGradSchemes
{
    default         corrected;
}
""")

    write(case, "system/fvSolution", "dictionary", """
solvers
{
    alpha.water
    {
        nCorrectors     1;
        nSubCycles      polynomial (0 4);
    }

    "pcorr.*"
    {
        solver          GAMG;
        smoother        DIC;
        tolerance       1e-10;
        relTol          0;
    }

    p_rgh               // GAMG: PCG needed ~100 iterations per solve here
    {
        solver          GAMG;
        smoother        DIC;
        tolerance       1e-7;
        relTol          0.05;
    }

    p_rghFinal
    {
        $p_rgh;
        tolerance       1e-7;
        relTol          0;
    }

    U
    {
        solver          smoothSolver;
        smoother        symGaussSeidel;
        tolerance       1e-6;
        relTol          0;
    }
}

PIMPLE
{
    momentumPredictor no;
    nCorrectors     3;
    nNonOrthogonalCorrectors 0;
}
""")

    write(case, "system/decomposeParDict", "dictionary", """
numberOfSubdomains %d;

method          scotch;
""" % nprocs)

    write(case, "constant/phaseProperties", "dictionary", """
phases          (water oil);

sigma           %s;
""" % g(sigma))
    for ph, mu, rho in (("water", mu_d, rho_d), ("oil", mu_c, rho_c)):
        write(case, "constant/physicalProperties." + ph, "dictionary", """
viscosityModel  constant;

nu              %s;        // mu = %s Pa s

rho             %s;
""" % (g(mu / rho), g(mu), g(rho)))
    write(case, "constant/momentumTransport", "dictionary", "simulationType  laminar;\n")
    write(case, "constant/g", "uniformDimensionedVectorField", """
dimensions      [acceleration];
value           (0 0 0);            // Bond number ~1e-3: gravity neglected
""")

    sym = """    symmetry
    {
        type            symmetryPlane;
    }
"""
    write(case, "0/U", "volVectorField", """
dimensions      [velocity];

internalField   uniform (0 0 0);

boundaryField
{
    inletOil
    {
        type            fixedValue;
        value           uniform (%s 0 0);        // Ca = %s
    }
    inletWater
    {
        type            fixedValue;
        value           uniform (0 %s 0);        // Q = %s
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform (0 0 0);
        value           uniform (0 0 0);
    }
    walls
    {
        type            noSlip;
    }
%s}
""" % (g(uc), g(ca), g(-ud), g(q), sym))

    write(case, "0/p_rgh", "volScalarField", """
dimensions      [pressure];

internalField   uniform 0;

boundaryField
{
    inletOil
    {
        type            fixedFluxPressure;
    }
    inletWater
    {
        type            fixedFluxPressure;
    }
    outlet
    {
        type            fixedValue;
        value           uniform 0;
    }
    walls
    {
        type            fixedFluxPressure;
    }
%s}
""" % sym)

    write(case, "0/alpha.water", "volScalarField", """
dimensions      [];

internalField
{
    type        zonal;

    defaultValue    0;

    zones
    {
        water           // side channel filled with water up to the junction
        {
            type            box;

            box             (0 %s -1) (%s 1 1);

            value           1;
        }
    }
}

boundaryField
{
    inletOil
    {
        type            fixedValue;
        value           uniform 0;
    }
    inletWater
    {
        type            fixedValue;
        value           uniform 1;
    }
    outlet
    {
        type            inletOutlet;
        inletValue      uniform 0;
    }
    walls
    {
        type            contactAngle;
        theta0          %s;
        limit           gradient;
        value           uniform 0;
    }
%s}
""" % (g(W * 1e-6), g(W * 1e-6), g(theta), sym))

    allrun = os.path.join(case, "Allrun")
    with open(allrun, "w") as f:
        f.write("""#!/bin/sh
# Mesh and run this case. ./Allrun mesh = mesh only (no solver).
cd ${0%/*} || exit 1
. $WM_PROJECT_DIR/bin/tools/RunFunctions

runApplication blockMesh
runApplication checkMesh
[ "$1" = "mesh" ] && exit 0

runApplication decomposePar
runParallel foamRun
runApplication reconstructPar
""")
    os.chmod(allrun, 0o755)
    print("  %-22s %6.0f k cells  U_oil %6.1f mm/s  U_water %6.1f mm/s  endTime %.4g s"
          % (os.path.relpath(case, root), cells / 1e3, uc * 1e3, ud * 1e3, t_end))


print("Writing cases from %s" % cfg_path)
for n in levels:
    if n % 2:
        sys.exit("ERROR: mesh level %d must be even (half depth = n/2 cells)" % n)
    for name, ca, q in cases:
        make(name, ca, q, n)
