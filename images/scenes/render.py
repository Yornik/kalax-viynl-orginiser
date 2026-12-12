#!/usr/bin/env python3
"""Rebuild the README pictures: OpenSCAD -> one STL per material -> Blender.

Works on Windows, macOS and Linux. Needs Python 3.8+, OpenSCAD and
Blender 4.x (an official build from blender.org: it has GPU rendering and
the OpenImageDenoise denoiser).

    python images/scenes/render.py                       # all 13 pictures
    python images/scenes/render.py --samples 32 --size 800 600   # quick draft
    python images/scenes/render.py --only standard-front-flag
    python images/scenes/render.py --device CPU

OpenSCAD and Blender are looked up on PATH and in the usual install folders.
Point at them with the OPENSCAD and BLENDER environment variables if needed.

License: CC BY-NC-SA 4.0. AI-generated, see README.md.
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # images/
BUILD = os.path.join(HERE, "build")

PARTS = ["orange", "orange_dark", "blue", "bed", "rec0", "rec1", "rec2",
         "white", "white_dark", "brass", "steel", "dark"]

# Flag centres in mm, from kallax_vinyl_divider.scad:
#   fx = plate_depth + flag_reach            (front face)
#   sx = plate_depth + straight_reach / 2    (straight tab)
#   fy = plate_height - 10 - 40 / 2          (flag middle, height)
CENTRES = {
    "standard": dict(fx=195, sx=197.5, fy=170),
    "large_350": dict(fx=315, sx=317.5, fy=284),
}


def shots(preset):
    c = CENTRES[preset]
    fx, sx, fy = c["fx"], c["sx"], c["fy"]
    # name, flag_style, scene, blender camera arguments
    out = [
        ("print-bed", "front", "bed", ["--dir", "0.55", "-0.75", "0.9"]),
        ("printing-2colour", "straight", "printing",
         ["--dir", "0.7", "-1", "0.45", "--center", sx, fy, 8, "--dist", 150, "--lens", 60]),
        ("front-flag", "front", "standing",
         ["--dir", "0.75", "-1", "0.4", "--center", fx, -15, fy, "--dist", 280, "--lens", 50]),
        ("straight-flag", "straight", "standing",
         ["--dir", "0.8", "-0.9", "0.35", "--center", sx, -1, fy, "--dist", 320, "--lens", 50]),
        ("in-kallax-front", "front", "shelf", ["--dir", "1", "-0.45", "0.4", "--lens", 40]),
        ("in-kallax-straight", "straight", "shelf", ["--dir", "1", "-0.45", "0.4", "--lens", 40]),
    ]
    if preset == "standard":
        # Macro of the finished front flag with 0.2 mm layer lines. The flag is
        # the same in both sizes, so one picture is enough. Frame is about
        # 65 mm wide: about 5 pixels per layer at 1600 px, so the lines
        # resolve without moire. The face was printed standing, so its layers
        # stack along world y when the divider stands.
        out.append(("front-flag-macro", "front", "standing",
                     ["--dir", "1", "-0.5", "0.3", "--center", fx + 3, -15, fy,
                      "--dist", 90, "--lens", 50, "--layers", "y", "--dof", 8]))
    return out


def find_tool(env, names, patterns):
    if os.environ.get(env):
        return os.environ[env]
    for n in names:
        p = shutil.which(n)
        if p:
            return p
    for pat in patterns:
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]  # newest version folder sorts last
    sys.exit(f"{names[0]} not found. Install it or set {env}=/path/to/{names[0]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--samples", type=int, default=256)
    ap.add_argument("--size", nargs=2, type=int, default=[1600, 1200])
    ap.add_argument("--device", choices=["auto", "GPU", "CPU"], default="auto")
    ap.add_argument("--only", nargs="*", help="picture names, e.g. standard-front-flag")
    ap.add_argument("--keep-build", action="store_true", help="keep the STL files")
    a = ap.parse_args()

    openscad = find_tool("OPENSCAD", ["openscad", "openscad-nightly"], [
        r"C:\Program Files\OpenSCAD*\openscad.com",
        r"C:\Program Files\OpenSCAD*\openscad.exe",
        "/Applications/OpenSCAD*.app/Contents/MacOS/OpenSCAD",
    ])
    blender = find_tool("BLENDER", ["blender"], [
        r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
    ])
    print("openscad:", openscad)
    print("blender: ", blender)
    os.makedirs(BUILD, exist_ok=True)

    for preset in ("standard", "large_350"):
        for shot, style, scene, cam in shots(preset):
            name = f"{preset}-{shot}"
            if a.only and name not in a.only:
                continue
            t0 = time.time()
            stls = []
            for part in PARTS:
                f = os.path.join(BUILD, f"{name}__{part}.stl")
                r = subprocess.run(
                    [openscad, "-q",
                     "-D", f'size_preset="{preset}"', "-D", f'flag_style="{style}"',
                     "-D", f'scene="{scene}"', "-D", f'part="{part}"',
                     "-o", f, os.path.join(HERE, "scenes.scad")],
                    capture_output=True, text=True)
                # an empty part is not an error, OpenSCAD just writes nothing
                if r.returncode == 0 and os.path.exists(f) and os.path.getsize(f) > 0:
                    stls.append(f)
                elif os.path.exists(f):
                    os.remove(f)
            print(f"{name}: {len(stls)} parts, rendering ...", flush=True)
            cmd = [blender, "-b", "-P", os.path.join(HERE, "render_blender.py"), "--",
                   "--samples", a.samples, "--size", *a.size, "--device", a.device,
                   "--out", os.path.join(OUT, f"{name}.png"), *cam, *stls]
            r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
            if r.returncode != 0 or "Saved:" not in r.stdout:
                print(r.stdout[-3000:], r.stderr[-3000:], sep="\n")
                sys.exit(f"Blender failed on {name}")
            dev = [l for l in r.stdout.splitlines() if l.startswith("render device")]
            print(f"  done in {time.time() - t0:.0f} s ({dev[0] if dev else 'device ?'})")

    if not a.keep_build:
        shutil.rmtree(BUILD, ignore_errors=True)


if __name__ == "__main__":
    main()
