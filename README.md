# Where's My Bowie? – A–Z Record Dividers for KALLAX

A way to organise a vinyl collection by letter in an IKEA KALLAX shelf.

These are 3D-printable letter dividers that stand between your LP records.
Each divider has a **tab** that sticks out past the record spines at the
front, so you can find "A", "B", "C" and so on at a glance.

**On Printables:** [Where's My Bowie? – A–Z Record Dividers for KALLAX](https://www.printables.com/model/1953896-wheres-my-bowie-a-z-record-dividers-for-kallax).
Post your makes and comments there.

![Two dividers in a KALLAX cube, bent tabs](images/standard-in-kallax-bent-tab.png)

> [!WARNING]
> **AI-generated code. Use at your own risk.**
>
> The OpenSCAD model, the scripts and this README were generated with the help
> of AI (Claude by Anthropic) and only checked lightly by a human. The
> measurements of IKEA KALLAX shelves and LP sleeves in this project are
> approximations and have not been checked against every product version.
>
> **No liability.** This project comes with no warranty of any kind. I am
> not liable for any damage to your IKEA KALLAX, your vinyl records, their
> sleeves, your 3D printer or anything else. I am also not liable if the dividers
> do not fit, do not work, break, or are simply not useful to you.
> Check the fit with one test print before you print a full set.
>
> **Not affiliated with IKEA.** IKEA and KALLAX are trademarks of Inter IKEA
> Systems B.V. This project is not made, endorsed or supported by IKEA. The
> names are only used to say which shelf the dividers are made for.

The pictures in this README are computer renders made with
[OpenSCAD](https://openscad.org/) and [Blender](https://www.blender.org/), not
photos of real prints.

## Two tab styles

| | `bent` tab | `side` tab (default) |
|---|---|---|
| Picture | ![bent tab](images/standard-bent-tab.png) | ![side tab](images/standard-side-tab.png) |
| Shape | L-shaped: a small face looks right at you | Flat tab that sticks out of the front edge, in line with the divider |
| Reading the letter | Head-on from the front | From the side, as you flip through the records |
| Covers record spines? | Yes: the 30 mm face sits in front of the spines of the records next to it | No |
| Two colours | Only with multi-colour painting in the slicer | Easy: one filament change at a set layer (see below) |
| Strength | Weak point at the 90° joint, reinforced with a 45° gusset (see the [review](#printability-and-strength-review)) | As strong as the plate itself |

Not sure? Print one of each. If covering a few spines bothers you, the
`side` tab is the better choice.

![Two dividers in a KALLAX cube, side tabs](images/standard-in-kallax-side-tab.png)

## Two sizes

| Preset | Plate (deep x high) | On the bed, `bent` / `side` | For printers like |
|---|---|---|---|
| `standard` (default) | 180 x 200 mm | 199 x 200 / 215 x 200 mm | Any 220 mm bed or bigger: Creality Ender-3 V3, Prusa MK4/MK4S (250 x 210), Prusa Core One, Bambu Lab A1, P1S, X1C (256 x 256) |
| `large_350` | 300 x 314 mm (LP sleeve size) | 319 x 314 / 335 x 314 mm | 350 x 350 mm beds: Creality K2 Plus, Sovol SV08, Voron 2.4 350 |

An LP sleeve is about 314 x 314 mm. The `standard` divider is smaller than a
sleeve, but it still stands up between the records and its flag lines up
with the spines at the front. The `large_350` divider is as tall as a sleeve and
almost as deep, so the flag sits near the top of the records.

| `standard` on a 256 mm bed | `large_350` on a 350 mm bed |
|---|---|
| ![standard on the bed](images/standard-print-bed.png) | ![large on the bed](images/large_350-print-bed.png) |

| `large_350` in a KALLAX, bent tabs | `large_350` in a KALLAX, side tabs |
|---|---|
| ![large, bent tabs](images/large_350-in-kallax-bent-tab.png) | ![large, side tabs](images/large_350-in-kallax-side-tab.png) |

| `large_350` bent tab | `large_350` side tab |
|---|---|
| ![large bent tab](images/large_350-bent-tab.png) | ![large side tab](images/large_350-side-tab.png) |

Your printer is smaller, for example a Prusa MINI (180 x 180 mm)? Choose
`size_preset = "custom"` and set `custom_plate_depth` and `custom_plate_height`
(for example 140 x 160 mm).

## Files

| Path | What it is |
|---|---|
| [`kallax_vinyl_divider.scad`](kallax_vinyl_divider.scad) | The model. Open it in OpenSCAD and use the Customizer. |
| [`3mf/`](3mf) | Ready-to-slice 3MF files: `3mf/<set>/kallax-divider_<set>_<letter>.3mf`, where `<set>` is `standard-220mm-bed_side-tab`, `standard-220mm-bed_bent-tab`, `large-350mm-bed_side-tab` or `large-350mm-bed_bent-tab`, for A to Z and 0-9. Every file name is unique, so they can also go into one flat folder. |
| [`export_3mf.sh`](export_3mf.sh) | Makes all 3MF files again (after you change settings) |
| [`make_release_zips.sh`](make_release_zips.sh) | Packs exported 3MF files into the flat release zips |
| [`.github/workflows/release.yml`](.github/workflows/release.yml) | Builds a new release with the zips when the model changes on `main` |
| [`images/scenes/`](images/scenes) | Scene file and scripts that render the README pictures (OpenSCAD + Blender), and [HANDOVER.md](images/scenes/HANDOVER.md) for rendering on your own GPU |
| [`LICENSE`](LICENSE) | CC BY-NC-SA 4.0 |

## Downloads

Every change to the model on `main` automatically builds a new
[release](../../releases/latest) with ready-to-slice zips: one per size and
tab style, the OpenSCAD source, and one with everything. The zips have no
subfolders, and every file name is unique.

The same files are also on
[Printables](https://www.printables.com/model/1953896-wheres-my-bowie-a-z-record-dividers-for-kallax).

## Make your own

1. Install [OpenSCAD](https://openscad.org/) (2021.01 or newer).
2. Open `kallax_vinyl_divider.scad`.
3. Open the Customizer (Window > Customizer). Choose the letter, the size preset
   and the tab style.
4. Press F6 to render, then File > Export > Export as 3MF.

From the command line:

```sh
# one divider
openscad -D 'letter="Q"' -D 'flag_style="bent"' -o Q.3mf kallax_vinyl_divider.scad

# a full set for a 350 mm bed
for L in A B C D E F G H I J K L M N O P Q R S T U V W X Y Z 0-9; do
  openscad -D "letter=\"$L\"" -D 'size_preset="large_350"' -o "divider_$L.3mf" kallax_vinyl_divider.scad
done

# all 108 files in 3mf/ (both sizes, both styles)
./export_3mf.sh
```

Useful settings:

| Setting | Default | What it does |
|---|---|---|
| `letter` | `A` | Text on the flag. One letter works best; `0-9` or `XYZ` also fit. The text is sized to fit the flag: all ordinary letters get the same height, and wide labels (W, `0-9`) are first narrowed a little, then made smaller, so they never run off the flag. |
| `max_squeeze` | 0.78 | How far a wide label may be narrowed before it is made smaller (1 = never narrow) |
| `font` | Liberation Sans Bold | Any font installed on your computer |
| `size_preset` | `standard` | `standard`, `large_350` or `custom` |
| `flag_style` | `side` | `side` or `bent` |
| `plate_thickness` | 2.0 mm | Use 2.4 mm for `large_350` if the plate feels too floppy |
| `flag_face_thickness` | 3.0 mm | `bent` only. Make it 4 mm for a tougher tab. |
| `flag_gusset` | 10 mm | `bent` only: the 45° support behind the face |
| `side_reach` | 35 mm | `side` only: how far the tab sticks out |
| `letter_both_sides` | yes | `side` only: also engrave the letter, mirrored, on the bed side |
| `edge_chamfer` | 0.4 mm | 45° chamfer on the bottom and top edges of the plate (0 = off) |
| `lightening_window` | yes | Cut a window out of the plate to save filament and print time |
| `engrave_plate` | yes | Also engrave the letter in the plate near the flag |

## Print settings

Both styles print **without supports**. Lay the 3MF flat on the bed as it is
exported: the plate is flat on the bed and the face of the `bent` tab stands up at
the front edge.

| Setting | Recommendation | Why |
|---|---|---|
| Material | **PETG** for the `bent` tab, PLA or PETG for the `side` tab | PETG bends before it breaks, so the bent tab survives knocks. PLA is stiffer, but brittle across layer lines. |
| Nozzle | 0.4 mm | |
| Layer height | 0.2 mm | The two-colour trick below assumes 0.2 mm layers |
| First layer | 0.2 mm, slow | The plate is large and thin: a good first layer is most of the job |
| Walls / perimeters | 3 (face of the bent tab: let it be solid) | At 2–3 mm thick, the plate and flag are almost all walls and top/bottom layers anyway |
| Top / bottom layers | 4 / 4 | Makes the 2 mm plate fully solid |
| Infill | 15–20 %, any pattern | Barely used, the parts are too thin |
| Brim | Not needed for PLA/PETG. For `large_350`, or ABS/ASA, add a 5 mm brim or mouse ears at the corners against warping. | |
| Bed | Smooth or textured PEI, clean. Glue stick for PETG on smooth PEI. | |
| Seam | Rear or aligned | Keeps the seam away from the flag face |
| Ironing | Optional, top surfaces only | Gives a nicer plate and a crisp letter on the `side` tab |
| Supports | Off | Nothing in the model needs them |

Filament per divider, from the model's volume (solid, default settings):
about 60–65 g for `standard` and about 100–105 g for `large_350`. A full
set of 27 is therefore roughly 1.7 kg (`standard`) or 2.8 kg (`large_350`).
Your slicer will show a bit less, because of the infill. Print time depends a
lot on the printer, so check your slicer.

### Two colours with a filament change (`side` tab)

![Side tab printing in two colours](images/standard-printing-2colour.png)

On the `side` tab the raised letter starts exactly at the top of the plate
(`plate_thickness`, 2.0 mm by default), and nothing else is above that height.
So one filament change gives you a letter in a second colour:

1. Slice with 0.2 mm layers.
2. In the layer preview, go to the first layer **above 2.0 mm** (the layer at
   2.2 mm).
3. Add a colour change there:
   - PrusaSlicer: click the "+" next to the layer slider.
   - Bambu Studio / OrcaSlicer: right-click the "+" on the layer slider and choose
     "Add color change" (or "Change filament" for an AMS).
   - Cura: Extensions > Post Processing > "Filament Change" at layer 11 (with 0.2
     mm layers and a 0.2 mm first layer).
4. Print. Swap to the second colour when the printer asks. With an AMS or MMU it
   happens on its own.

If you change `plate_thickness`, the layer to change at moves with it.

The `bent` tab has its letter on a standing face, so a layer change would
colour the whole top of the face. For a two-colour `bent` tab, use colour
painting in your slicer (Bambu Studio / OrcaSlicer / PrusaSlicer MMU painting)
on the letter.

## Printability and strength review

This is a design review of the model, not a test of real prints.

### `bent` tab

- **The 90° joint is the weak point.** The flag face is printed standing up,
  so its layer lines run across the root where it meets the flat arm. A
  push on the face toward the records bends it right at that root, across the
  layer lines. 3D prints are weakest in exactly that direction. With a thin
  face and only a small fillet (the first version), it would most likely snap
  off at the first knock.
- **What the model does about it now:**
  - a **45° gusset** (`flag_gusset`, 10 mm) behind the face. It spreads the load
    over a much bigger area and prints without supports, because 45° is a safe
    overhang;
  - a thicker face (`flag_face_thickness` 3 mm, was 2.4 mm);
  - the bed-side corners of the face are square, so its whole foot is fused to
    the arm;
  - **rounded inside corners** (`joint_radius`, 4 mm) where the arm joins the
    plate. Sharp inside corners are where cracks start.
- **Still true:** pulling the flag forward (using it as a handle) loads the
  joint across the layer lines. Lift the divider by the plate, not by the
  flag. Use PETG (more forgiving than PLA here). For extra strength, set
  `flag_face_thickness = 4` and `flag_gusset = 12`.
- **Layer lines:** the flag face is printed standing up, so its 0.2 mm
  layers run across the face, and across the letter, as vertical lines:

  ![Macro of the bent tab with layer lines](images/standard-bent-tab-macro.png)

- **Overhangs:** the raised letter sticks 1 mm out of a standing wall. That
  is a tiny overhang that every printer handles. The rounded top corners of the
  face are fine as well.
- **Usability trade-off:** the face covers the spines of the records right
  next to it (about 30 mm). That is the price of being able to read it
  head-on.

### `side` tab

- Everything is in the plane of the plate and printed flat, so the tab is
  **as strong as the plate**. Layer lines play no part in how it bends.
- The tab can flex sideways a little when you flip through records. That is
  fine, and with PETG it springs back.
- The mirrored letter on the bed side is engraved 0.6 mm deep. Its "ceiling"
  is a short bridge, which prints cleanly. Turn `letter_both_sides` off if your
  first layer squishes it shut (elephant's foot).

### Plate (both styles)

- 2 mm is plenty for `standard`, because the records lean against it from both
  sides. For `large_350`, 2.4 mm feels a lot more solid.
- The window keeps a 25 mm border all around, and the area behind the flag
  stays solid.
- Corners: **rounded where you look at them from above, chamfered where an
  edge faces the bed.** The plate's outline corners are rounded
  (`corner_radius` 8 mm). They are vertical walls, so a round prints just as
  easily as a chamfer, round corners are less likely to lift from the bed,
  and they don't dent record sleeves. The
  bottom and top edges all around the plate and the window have a 0.4 mm
  45° chamfer (`edge_chamfer`). That hides "elephant's foot" from the first
  layer and makes the divider slide more easily between sleeves. The gusset
  behind the `bent` tab is a 45° chamfer as well, not a curved fillet: it
  has more material, so it's stiffer, and it prints cleanly.
- PLA softens at around 55–60 °C. Keep a PLA shelf out of strong direct
  sunlight. PETG handles a bit more heat.

## Rebuilding the pictures

```sh
python images/scenes/render.py                            # needs OpenSCAD and Blender 4.4+
python images/scenes/render.py --samples 32 --size 800 600 # quick draft
```

`render.py` exports each material of a scene from OpenSCAD as its own STL.
`render_blender.py` then lights the scene and renders it in Blender (Cycles),
with soft shadows. It uses the GPU when Blender finds one (OptiX on NVIDIA).
The pictures in the repository now are low-resolution CPU drafts. See
[`images/scenes/HANDOVER.md`](images/scenes/HANDOVER.md) for rendering the final
ones on a PC with a GPU.

## License

[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)
(Attribution-NonCommercial-ShareAlike 4.0 International), see [LICENSE](LICENSE).

You may share and remix this design, and print it for yourself, as long as
you give credit, do not use it commercially (for example, do not sell prints)
and share your remixes under the same license.
