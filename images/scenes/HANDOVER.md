# Rendering the README pictures on your own PC

The pictures in `images/*.png` that are in the repository now are quick CPU
drafts (640 x 480, few samples, no denoising). They come from a cloud
machine without a GPU. Render the final ones on a PC with a decent GPU.

## What you need

- **Blender 4.4 or newer** from [blender.org](https://www.blender.org/download/).
  For an NVIDIA RTX 50-series card (for example an RTX 5080), use 4.4 or newer:
  older versions do not support those cards. The official build has OptiX and
  the OpenImageDenoise denoiser.
- **OpenSCAD** 2021.01 or newer from [openscad.org](https://openscad.org/downloads.html).
  A recent nightly build is much faster (Manifold backend); `render.py` prefers
  `C:\Program Files\OpenSCAD (Nightly)` when both are installed. It exports
  all STLs in parallel, then renders the pictures one by one on the GPU.
- **Python 3.8+**.
- **Git**, and this repository cloned with the branch checked out:

  ```sh
  git clone https://github.com/Yornik/kalax-viynl-orginiser
  cd kalax-viynl-orginiser
  git checkout claude/festive-ride-2klfhc
  ```

## Run it yourself

```sh
python images/scenes/render.py
```

That renders all 13 pictures at 1600 x 1200 with 256 samples on the GPU
(OptiX on NVIDIA), with denoising. On an RTX 5080, expect seconds per picture,
not minutes. Options:

```sh
python images/scenes/render.py --samples 32 --size 800 600     # quick look
python images/scenes/render.py --samples 1024 --size 2400 1800 # extra sharp
python images/scenes/render.py --only standard-front-flag large_350-in-kallax-front
```

If OpenSCAD or Blender is not found, set `OPENSCAD` or `BLENDER` to the
program's full path. On Windows, OpenSCAD's `openscad.com` gives the best
console output.

## Or hand it to Claude Code on your PC

Open Claude Code in any folder and paste this:

```text
Clone https://github.com/Yornik/kalax-viynl-orginiser into the current
folder (skip the clone if it is already there), cd into it, then check
out the branch claude/festive-ride-2klfhc and pull it.

Then render the README pictures for this repo on my GPU. Read
images/scenes/HANDOVER.md first. The pipeline is images/scenes/render.py
(OpenSCAD exports one STL per material from images/scenes/scenes.scad, then
images/scenes/render_blender.py renders them in Blender Cycles).

1. Check that Blender 4.4+ and OpenSCAD are installed and find their paths
   (set the BLENDER / OPENSCAD environment variables for the run if they are
   not on PATH). My GPU is an RTX 5080. Make sure the log line
   "render device: OPTIX / ..." shows up. If it says CPU, find out why before
   going on (Blender version, driver, Cycles device preferences).
2. Do a draft pass: `python images/scenes/render.py --samples 32 --size 800 600`.
   Look at every one of the 13 PNGs in images/ and check: subject well
   framed and not cut off, orange plastic saturated (not washed out), soft
   shadows visible, letters readable. The intended content of each picture is
   in the "Pictures" table in images/scenes/HANDOVER.md. Fix camera values in
   render.py (shots()) and lights/materials/exposure in render_blender.py until
   all 13 look good. Do not change kallax_vinyl_divider.scad.
3. Final pass: `python images/scenes/render.py --samples 512`. Look at all 13
   again.
4. Commit only images/*.png and any changes to images/scenes/, on the branch
   claude/festive-ride-2klfhc, and push. Do not commit images/scenes/build/.
   Tell me what you changed and anything that still looks off.
```

## Pictures

| File | Should show |
|---|---|
| `*-print-bed.png` | The divider lying flat on a dark print bed, with the front flag face standing up at the front edge |
| `*-printing-2colour.png` | Close-up of a `straight` tab mid-print: orange plate layers with a galaxy-black letter half printed on top (after the filament change), with a nozzle above it |
| `*-front-flag.png` | The `front` flag: an L-shaped face with a raised "B" and the 45° gusset behind it. The letter must be readable. |
| `*-straight-flag.png` | The `straight` tab sticking forward out of the plate, with a readable letter on its side |
| `*-in-kallax-front.png` / `*-in-kallax-straight.png` | A white KALLAX-like cube full of LP sleeves, with two dividers (orange A, galaxy-black B) and their flags visible at the front |

| `standard-front-flag-macro.png` | Macro of the finished `front` flag (about 65 mm wide), with 0.2 mm layer lines running vertically across the face and the letter, and shallow depth of field |

| `printables-cover.png` / `printables-cover-straight.png` | Printables cover (and an alternative): one KALLAX cube with dark LP sleeves and 5 dividers A to E in orange, blue, green, yellow and red, as a plain living-room product photo, 2400 x 1800, with the disclosure label "3D render · Design made with AI assistance". The `-clean.png` files are the same renders without the label. |

All `straight` flags are shown printed in two colours: the raised letter on
top of the tab is a separate part (galaxy black, or orange on the galaxy-black
divider), as after a filament change at the top of the plate. LP sleeves are
1 to 4 LPs thick (about 3 to 10.5 mm), stand a little uneven, and each one
gets its own shade and sometimes a thin plain print line on the spine.

`*` is `standard` and `large_350`. With the macro (`standard` only: the flag is the same in both sizes), that makes 13 pictures in all.

## Settings worth knowing (render_blender.py)

| Option | Default | Note |
|---|---|---|
| `--device` | `auto` | `auto` uses OptiX > CUDA > HIP > oneAPI > Metal > CPU |
| `--samples` | 256 (render.py) | Adaptive sampling is on, so more samples mostly cost time in noisy areas |
| `--exposure` | -1.0 | Darker or lighter overall |
| `--view` | `Standard` | `AgX` gives softer highlights but less saturated orange |
| PLA material | parts in `PLA` | Satin, IOR 1.46, thin coat, a little subsurface scattering, in `material()` |
| Colours | `MATERIALS` | Made to look like Prusament "Prusa Orange" and "Galaxy Black" (black with glitter flakes, `add_flakes()`) |
| `--layers x/y/z` | macro only | 0.2 mm layer-line bump along that world axis. Only for close-ups: below about 2 pixels per layer, the lines turn into moiré. |
| `--dof F` | macro only | Depth of field at f-stop F, focused on `--center` |
| `--room` | cover only | Off-white wall, matte floor, neutral light, a soft window light from the upper left (`--window`), no rim light |
| Lights | key 18, fill 2.5, rim 10 | Power scales with scene size, see `area_light()` |

## Printables covers

```sh
python images/scenes/render.py --only printables-cover printables-cover-straight --samples 512 --size 2400 1800
```

That renders `images/printables-cover-clean.png` and
`images/printables-cover-straight-clean.png`, then `add_label.py` (Pillow)
writes the labelled `printables-cover.png` and `printables-cover-straight.png`.
The main cover (`printables-cover-straight.png`) also gets the project title
and a subtitle (`COVER_TITLES` in render.py, `--title` / `--subtitle` in
add_label.py): white text on a soft fade from the top edge.
Keep the flags and the label inside the centre square (x 300 to 2100 at
2400 px): Printables may crop to square or 5:4.
