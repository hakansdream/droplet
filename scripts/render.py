"""
Render the water interface (alpha.water = 0.5) of a reconstructed case to PNG frames.
Run with ParaView's pvbatch (no GUI needed):

  pvbatch scripts/render.py cases/<case> [out_dir] [title]

The half-depth domain is mirrored at the symmetry plane so the full channel
is shown. Frames go to <out_dir>/frame_0000.png ... (default <case>/frames).
"""
import os
import sys

from paraview.simple import *

case = os.path.abspath(sys.argv[1].rstrip("/"))
out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(case, "frames")
title = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(case)
os.makedirs(out, exist_ok=True)

foam = os.path.join(case, "case.foam")
open(foam, "a").close()

reader = OpenFOAMReader(FileName=foam)
reader.MeshRegions = ["internalMesh"]
reader.CellArrays = ["alpha.water"]
reader.UpdatePipelineInformation()
times = list(reader.TimestepValues)

full = Reflect(Input=reader)
full.Plane = "Z Max"                       # symmetry plane at z = W/2
full.CopyInput = 1

pts = CellDatatoPointData(Input=full)
water = Contour(Input=pts)
water.ContourBy = ["POINTS", "alpha.water"]
water.Isosurfaces = [0.5]
water.ComputeNormals = 1

edges = FeatureEdges(Input=ExtractSurface(Input=full))
edges.BoundaryEdges = 0
edges.NonManifoldEdges = 0
edges.ManifoldEdges = 0
edges.FeatureAngle = 60

view = CreateRenderView()
view.ViewSize = [1600, 560]
view.OrientationAxesVisibility = 0
view.Background = [1, 1, 1]
try:
    view.UseColorPaletteForBackground = 0
except AttributeError:
    pass

d = Show(water, view)
d.ColorArrayName = ["POINTS", ""]
d.DiffuseColor = [0.13, 0.45, 0.85]
d.Specular = 0.4
e = Show(edges, view)
e.ColorArrayName = ["POINTS", ""]
e.DiffuseColor = [0.25, 0.25, 0.25]
e.AmbientColor = [0.25, 0.25, 0.25]
e.LineWidth = 2

stamp = AnnotateTimeFilter(Input=reader)
stamp.Format = title + "    t = {time:.2f} ms"
stamp.Scale = 1000.0
s = Show(stamp, view)
s.FontSize = 22
s.Color = [0.1, 0.1, 0.1]
s.WindowLocation = "Upper Left Corner"

# oblique view from above, oil enters on the left, water from the top channel
# (set after the first Render, which resets the camera)
view.ViewTime = times[0]
Render(view)
view.CameraFocalPoint = [0.00050, 0.00019, 0.00005]
view.CameraPosition = [0.00050, -0.00105, 0.00185]
view.CameraViewUp = [0, 0.82, 0.57]
view.CameraParallelProjection = 1
view.CameraParallelScale = 0.000275

for i, t in enumerate(times):
    view.ViewTime = t
    Render(view)
    SaveScreenshot(os.path.join(out, "frame_%04d.png" % i), view, ImageResolution=[1600, 560])
print("wrote %d frames to %s" % (len(times), out))
