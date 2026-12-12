#!/usr/bin/env python3
"""Rebuild the README pictures: OpenSCAD -> one STL per material -> Blender.

Works on Windows, macOS and Linux. Needs Python 3.8+, OpenSCAD and
Blender 4.x (an official build from blender.org: it has GPU rendering and
the OpenImageDenoise denoiser).

    python images/scenes/render.py                       # all 13 pictures
    python images/scenes/render.py --samples 32 --size 800 600   # quick draft
    python images/scenes/render.py --only standard-bent-tab
    python images/scenes/render.py --device CPU
    python images/scenes/render.py --only printables-cover printables-cover-side-tab \
        --samples 512 --size 2400 1800                  # Printables covers

The covers are written as images/<name>-clean.png; add_label.py then adds
the disclosure label and writes images/<name>.png.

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
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # images/
BUILD = os.path.join(HERE, "build")

PARTS = ["orange", "orange_dark", "black", "black_dark", "blue", "green",
         "yellow", "red", "letter_black", "letter_orange", "bed",
         *[f"rec{i}" for i in range(7)], *[f"drec{i}" for i in range(7)], "white", "brass", "steel", "dark"]

# Flag centres in mm, from kallax_vinyl_divider.scad:
#   fx = plate_depth + flag_reach            (face of the bent tab)
#   sx = plate_depth + side_reach / 2        (side tab)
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
        # seen from the flag side, so the standing face and its letter show
        ("print-bed", "bent", "bed", ["--dir", "0.9", "-0.6", "0.8"]),
        # look-at a little low: the print head block goes up, out of the way
        ("printing-2colour", "side", "printing",
         ["--dir", "0.7", "-1", "0.4", "--center", sx, fy, 3, "--dist", 135, "--lens", 60]),
        ("bent-tab", "bent", "standing",
         ["--dir", "1", "-0.8", "0.7", "--center", fx - 5, -15, fy + 5, "--dist", 240, "--lens", 50]),
        ("side-tab", "side", "standing",
         ["--dir", "0.85", "-0.9", "0.55", "--center", sx - 5, -1, fy + 5, "--dist", 240, "--lens", 50]),
        # tight on the tabs (they fill at least a third of the frame), with
        # the front edge of the cube for context; a sweep instead of a
        # horizon, and a soft front light into the shelf
        ("in-kallax-bent-tab", "bent", "shelf",
         ["--dir", "1", "-0.45", "0.32", "--center", 388, 150, fy - 5, "--dist", 380,
          "--lens", 50, "--sweep", "--front-fill", 6]),
        # more from the side: the side tabs carry the letter on their side
        ("in-kallax-side-tab", "side", "shelf",
         ["--dir", "1", "-0.9", "0.28", "--center", 388, 150, fy - 5, "--dist", 380,
          "--lens", 50, "--sweep", "--front-fill", 6]),
    ]
    if preset == "standard":
        # Macro of the finished bent tab with 0.2 mm layer lines. The flag is
        # the same in both sizes, so one picture is enough. Frame is about
        # 65 mm wide: about 5 pixels per layer at 1600 px, so the lines
        # resolve without moire. The face was printed standing, so its layers
        # stack along world y when the divider stands.
        out.append(("bent-tab-macro", "bent", "standing",
                     ["--dir", "1", "-0.5", "0.3", "--center", fx + 3, -15, fy,
                      "--dist", 90, "--lens", 50, "--layers", "y", "--dof", 8]))
    return out


# Title on the main cover (add_label.py --title / --subtitle)
COVER_TITLES = {
    "printables-cover-side-tab": ("Where's My Bowie?",
                                  "A\u2013Z record dividers for IKEA KALLAX"),
}


def covers():
    """Printables cover pictures: (name, preset, flag_style, scene, camera)."""
    c = CENTRES["standard"]
    # Dividers stand at y = 56, 107, 158, 209, 260 mm (see the "cover" scene);
    # the face of a bent tab reaches 30 mm to -y from its divider.
    return [
        # three-quarter view from slightly left and above, flag faces head-on
        ("printables-cover", "standard", "bent", "cover",
         ["--dir", "1", "-0.45", "0.25", "--center", c["fx"] + 195, 140, c["fy"] + 5,
          "--dist", 700, "--lens", 70, "--room"]),
        # about 45 degrees from the left: the letters on the tab sides face it.
        # The main Printables cover: close, so the flags carry the thumbnail.
        ("printables-cover-side-tab", "standard", "side", "cover",
         ["--dir", "1", "-0.9", "0.28", "--center", c["sx"] + 185, 160, c["fy"] + 8,
          "--dist", 560, "--lens", 70, "--room", "--exposure", "-0.8"]),
    ]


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
    ap.add_argument("--only", nargs="*", help="picture names, e.g. standard-bent-tab")
    ap.add_argument("--keep-build", action="store_true", help="keep the STL files")
    a = ap.parse_args()

    openscad = find_tool("OPENSCAD", ["openscad", "openscad-nightly"], [
        # the nightly first: much faster (Manifold) than 2021.01
        r"C:\Program Files\OpenSCAD (Nightly)\openscad.com",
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

    jobs = [(f"{preset}-{shot}", preset, style, scene, cam)
            for preset in ("standard", "large_350")
            for shot, style, scene, cam in shots(preset)]
    jobs += covers()
    jobs = [j for j in jobs if not a.only or j[0] in a.only]
    is_cover = {name for name, *_ in covers()}

    # 1. OpenSCAD: one STL per picture and material. Each run uses one CPU
    #    core, so run them all in parallel.
    def export(name, preset, style, scene, part):
        f = os.path.join(BUILD, f"{name}__{part}.stl")
        r = subprocess.run(
            [openscad, "-q",
             "-D", f'size_preset="{preset}"', "-D", f'flag_style="{style}"',
             "-D", f'scene="{scene}"', "-D", f'part="{part}"',
             "-o", f, os.path.join(HERE, "scenes.scad")],
            capture_output=True, text=True)
        # an empty part is not an error, OpenSCAD just writes nothing
        if r.returncode == 0 and os.path.exists(f) and os.path.getsize(f) > 0:
            return f
        if os.path.exists(f):
            os.remove(f)
        return None

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=os.cpu_count() or 4) as pool:
        futures = {name: [pool.submit(export, name, preset, style, scene, part)
                          for part in PARTS]
                   for name, preset, style, scene, _ in jobs}
        stls = {name: [f for f in (x.result() for x in fs) if f]
                for name, fs in futures.items()}
    print(f"OpenSCAD: {sum(map(len, stls.values()))} parts in {time.time() - t0:.0f} s",
          flush=True)

    # 2. Blender: one picture at a time; a single render already fills the GPU.
    for name, _, _, _, cam in jobs:
        t0 = time.time()
        print(f"{name}: {len(stls[name])} parts, rendering ...", flush=True)
        cmd = [blender, "-b", "-P", os.path.join(HERE, "render_blender.py"), "--",
               "--samples", a.samples, "--size", *a.size, "--device", a.device,
               "--out", os.path.join(OUT, f"{name}-clean.png" if name in is_cover
                                     else f"{name}.png"), *cam, *stls[name]]
        r = subprocess.run([str(x) for x in cmd], capture_output=True, text=True)
        if r.returncode != 0 or "Saved:" not in r.stdout:
            print(r.stdout[-3000:], r.stderr[-3000:], sep="\n")
            sys.exit(f"Blender failed on {name}")
        dev = [l for l in r.stdout.splitlines() if l.startswith("render device")]
        print(f"  done in {time.time() - t0:.0f} s ({dev[0] if dev else 'device ?'})")
        if name in is_cover:
            # separate step: the disclosure label, drawn with Pillow
            subprocess.run([sys.executable, os.path.join(HERE, "add_label.py"),
                            os.path.join(OUT, f"{name}-clean.png"),
                            os.path.join(OUT, f"{name}.png"),
                            *(["--title", COVER_TITLES[name][0],
                               "--subtitle", COVER_TITLES[name][1]]
                              if name in COVER_TITLES else [])], check=True)

    if not a.keep_build:
        shutil.rmtree(BUILD, ignore_errors=True)


if __name__ == "__main__":
    main()
