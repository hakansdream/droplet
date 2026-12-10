#!/usr/bin/env python3
"""
Turn rendered frames (scripts/render.py) into a looping GIF; no ffmpeg needed.

  python3 scripts/makeGif.py <frames_dir> <out.gif> [--width 1200] [--fps 10]
"""
import glob
import sys

from PIL import Image


def opt(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


args = [a for a in sys.argv[1:] if not a.startswith("--")]
frames_dir, out = args[0], args[1]
width, fps = opt("--width", 1200), opt("--fps", 10)

files = sorted(glob.glob(frames_dir.rstrip("/") + "/frame_*.png"))
if not files:
    sys.exit("no frame_*.png in %s" % frames_dir)
imgs = []
for f in files:
    im = Image.open(f).convert("RGB")
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    imgs.append(im.quantize(colors=64, method=Image.Quantize.MEDIANCUT))
imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=round(1000 / fps),
             loop=0, optimize=True)
print("%s: %d frames, %d x %d" % (out, len(imgs), imgs[0].width, imgs[0].height))
