# Render README pictures in Blender (Cycles) with soft lights and shadows.
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
#
# Normally started by render.py. By hand:
#   blender -b -P render_blender.py -- --out pic.png \
#       --dir 1 -0.6 0.7 [--center x y z --dist d] [--device GPU] part1.stl ...
# The material of each STL comes from the end of its file name
# (..._orange.stl, ..._bed.stl, ...). Sizes are in mm.
import argparse
import colorsys
import math
import os
import random
import sys
import zlib

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--dir", nargs=3, type=float, default=[1, -0.6, 0.7])
ap.add_argument("--center", nargs=3, type=float)
ap.add_argument("--dist", type=float)
ap.add_argument("--lens", type=float, default=50)
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--exposure", type=float, default=-1.0)
ap.add_argument("--look", default="None")
ap.add_argument("--view", default="Standard")
ap.add_argument("--size", nargs=2, type=int, default=[1600, 1200])
ap.add_argument("--device", choices=["auto", "GPU", "CPU"], default="auto",
                help="auto: use a GPU if Blender finds one (OptiX/CUDA/HIP/oneAPI/Metal)")
ap.add_argument("--layers", choices=["x", "y", "z"],
                help="add 0.2 mm layer lines on the PLA parts; the world axis that "
                     "was 'up' on the print bed (z for parts lying as printed, "
                     "y for standing dividers). Only for close-ups: below about "
                     "2 pixels per layer the lines turn into moire.")
ap.add_argument("--layer-height", type=float, default=0.2, help="mm")
ap.add_argument("--dof", type=float, help="depth of field: f-stop (e.g. 4), focus on --center")
ap.add_argument("--room", action="store_true",
                help="plain living-room look: off-white wall behind the scene, matte "
                     "floor, neutral light, one big soft window light from the upper "
                     "left, a weak fill and no rim light (for the Printables cover)")
ap.add_argument("--window", nargs=4, type=float, default=[0.35, -1.5, 0.9, 0.8],
                help="--room only: window light offset x y z and size (x scene size)")
ap.add_argument("stls", nargs="+")
a = ap.parse_args(argv)

# Parts that are 3D-printed get the PLA material below.
PLA = {"orange", "orange_dark", "black", "black_dark",
       "blue", "green", "yellow", "red", "letter_black", "letter_orange"}
# Galaxy-black PLA: black with small glittering flakes.
GALAXY = {"black", "black_dark", "letter_black"}

MATERIALS = {
    # name: (base colour, roughness, metallic)
    # Prusament-like "Prusa Orange" (about sRGB #F96A18) and "Galaxy Black"
    "orange": ((0.95, 0.145, 0.009), 0.45, 0.0),
    "orange_dark": ((0.70, 0.10, 0.006), 0.50, 0.0),
    "black": ((0.012, 0.012, 0.014), 0.45, 0.0),
    "black_dark": ((0.008, 0.008, 0.009), 0.50, 0.0),
    # second-colour letters on side tabs
    "letter_black": ((0.012, 0.012, 0.014), 0.45, 0.0),
    "letter_orange": ((0.95, 0.145, 0.009), 0.45, 0.0),
    # more divider colours for the cover: like plain PLA, not neon
    "blue": ((0.02, 0.17, 0.72), 0.45, 0.0),
    "green": ((0.10, 0.55, 0.15), 0.45, 0.0),
    "yellow": ((0.95, 0.70, 0.05), 0.45, 0.0),
    "red": ((0.80, 0.08, 0.06), 0.45, 0.0),
    "bed": ((0.02, 0.02, 0.025), 0.4, 0.0),
    # LP sleeves (spines): colours of real record sleeves, a bit faded.
    # Rough ones are plain cardboard, smoother ones laminated sleeves.
    "rec0": ((0.55, 0.50, 0.40), 0.75, 0.0),   # cream / off-white
    "rec1": ((0.035, 0.035, 0.037), 0.35, 0.0), # black, laminated
    "rec2": ((0.30, 0.07, 0.05), 0.6, 0.0),    # faded red
    "rec3": ((0.05, 0.09, 0.20), 0.45, 0.0),   # navy
    "rec4": ((0.42, 0.30, 0.09), 0.7, 0.0),    # mustard
    "rec5": ((0.30, 0.30, 0.29), 0.65, 0.0),   # grey
    "rec6": ((0.50, 0.50, 0.50), 0.45, 0.0),   # saturated: see BRIGHT
    # the same, much darker, for the cover: the coloured flags must pop
    "drec0": ((0.17, 0.155, 0.13), 0.75, 0.0),
    "drec1": ((0.025, 0.025, 0.027), 0.35, 0.0),
    "drec2": ((0.09, 0.025, 0.02), 0.6, 0.0),
    "drec3": ((0.02, 0.03, 0.065), 0.45, 0.0),
    "drec4": ((0.12, 0.085, 0.03), 0.7, 0.0),
    "drec5": ((0.07, 0.07, 0.068), 0.65, 0.0),
    "drec6": ((0.20, 0.20, 0.20), 0.45, 0.0),
    "white": ((0.85, 0.85, 0.83), 0.55, 0.0),
    "brass": ((0.80, 0.60, 0.20), 0.25, 1.0),
    "steel": ((0.60, 0.60, 0.62), 0.30, 1.0),
    "dark": ((0.05, 0.05, 0.05), 0.5, 0.0),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def set_input(node, names, value):
    """Set the first input that exists: input names differ between Blender versions."""
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def add_layer_lines(m, bsdf, axis, layer_mm):
    """Rounded ridges every layer_mm along a world axis, as a bump map.

    |sin(pi * pos / h)| gives a round top per layer and a sharp groove between
    layers, like the side wall of an FDM print. Faces that are flat to the
    axis (top and bottom of a plate) get no lines, as in a real print.
    """
    nt = m.node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = math.pi / (layer_mm * 0.001)  # scene is in metres
    nt.links.new(sep.outputs[axis.upper()], mul.inputs[0])
    sin = nt.nodes.new("ShaderNodeMath")
    sin.operation = "SINE"
    nt.links.new(mul.outputs[0], sin.inputs[0])
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    nt.links.new(sin.outputs[0], ab.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = layer_mm * 0.001 * 0.25
    nt.links.new(ab.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def add_flakes(m, bsdf, cell_mm=0.12, share=0.025):
    """Glitter for galaxy-black PLA: a small share of tiny Voronoi cells become
    bright metallic flakes, each tilted a little differently so they sparkle
    at different angles."""
    nt = m.node_tree
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 1 / (cell_mm * 0.001)  # scene is in metres
    nt.links.new(geo.outputs["Position"], vor.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vor.outputs["Color"], sep.inputs[0])
    mask = nt.nodes.new("ShaderNodeMath")
    mask.operation = "GREATER_THAN"
    mask.inputs[1].default_value = 1 - share
    nt.links.new(sep.outputs[0], mask.inputs[0])
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    col.inputs["A"].default_value = bsdf.inputs["Base Color"].default_value
    col.inputs["B"].default_value = (0.75, 0.75, 0.80, 1)
    nt.links.new(mask.outputs[0], col.inputs["Factor"])
    nt.links.new(col.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(mask.outputs[0], bsdf.inputs["Metallic"])
    # tilt: normal + (random cell colour - 0.5) * 0.6, only on flakes
    off = nt.nodes.new("ShaderNodeVectorMath")
    off.operation = "SUBTRACT"
    off.inputs[1].default_value = (0.5, 0.5, 0.5)
    nt.links.new(vor.outputs["Color"], off.inputs[0])
    sc = nt.nodes.new("ShaderNodeVectorMath")
    sc.operation = "MULTIPLY"
    nt.links.new(off.outputs[0], sc.inputs[0])
    amt = nt.nodes.new("ShaderNodeMath")
    amt.operation = "MULTIPLY"
    amt.inputs[1].default_value = 0.6
    nt.links.new(mask.outputs[0], amt.inputs[0])
    cmb = nt.nodes.new("ShaderNodeCombineXYZ")
    for i in range(3):
        nt.links.new(amt.outputs[0], cmb.inputs[i])
    nt.links.new(cmb.outputs[0], sc.inputs[1])
    add = nt.nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    nt.links.new(geo.outputs["Normal"], add.inputs[0])
    nt.links.new(sc.outputs[0], add.inputs[1])
    nrm = nt.nodes.new("ShaderNodeVectorMath")
    nrm.operation = "NORMALIZE"
    nt.links.new(add.outputs[0], nrm.inputs[0])
    nt.links.new(nrm.outputs[0], bsdf.inputs["Normal"])
    rough = nt.nodes.new("ShaderNodeMath")
    rough.operation = "MULTIPLY_ADD"  # flakes: roughness 0.15, rest unchanged
    rough.inputs[1].default_value = 0.15 - bsdf.inputs["Roughness"].default_value
    rough.inputs[2].default_value = bsdf.inputs["Roughness"].default_value
    nt.links.new(mask.outputs[0], rough.inputs[0])
    nt.links.new(rough.outputs[0], bsdf.inputs["Roughness"])


def add_sleeve_colour(m, bsdf):
    """Each LP sleeve is its own object with its own colour in Object > Color
    (set in the sleeve staging below), so one material serves all of them."""
    info = m.node_tree.nodes.new("ShaderNodeObjectInfo")
    m.node_tree.links.new(info.outputs["Color"], bsdf.inputs["Base Color"])


def material(name):
    col, rough, metal = MATERIALS.get(name, ((0.7, 0.7, 0.7), 0.5, 0.0))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if name in PLA:
        # PLA: satin, a bit glossier than generic plastic, IOR about 1.46,
        # a thin glossy "skin" and a little light scattering inside, which
        # makes thin edges glow slightly like a real print.
        bsdf.inputs["Roughness"].default_value = 0.38
        set_input(bsdf, ["IOR"], 1.46)
        set_input(bsdf, ["Coat Weight", "Clearcoat"], 0.08)
        set_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.25)
        set_input(bsdf, ["Subsurface Weight", "Subsurface"], 0.15)
        set_input(bsdf, ["Subsurface Radius"], (1.0, 0.45, 0.25))
        set_input(bsdf, ["Subsurface Scale"], 0.0008)  # about 1 mm, in metres
        if name in GALAXY:
            set_input(bsdf, ["Subsurface Weight", "Subsurface"], 0.0)
            add_flakes(m, bsdf)
        if a.layers:
            add_layer_lines(m, bsdf, a.layers, a.layer_height)
    if name.startswith(("rec", "drec")):
        add_sleeve_colour(m, bsdf)
    return m


# --- import the parts (mm -> m) -------------------------------------------
objs = []
for path in a.stls:
    if os.path.getsize(path) == 0:
        continue
    bpy.ops.wm.stl_import(filepath=path, global_scale=0.001)
    ob = bpy.context.selected_objects[0]
    key = os.path.splitext(os.path.basename(path))[0].split("__")[-1]
    ob.data.materials.append(material(key))
    # flat faces but smooth-ish shading on curves
    for p in ob.data.polygons:
        # round metal parts (nozzle, heater): smooth sides, flat caps
        p.use_smooth = key in ("brass", "steel") and abs(p.normal.z) < 0.99
    if key.startswith(("rec", "drec")):
        # one object per sleeve, so each gets its own random shade
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.separate(type="LOOSE")
        bpy.ops.object.mode_set(mode="OBJECT")
        objs.extend(bpy.context.selected_objects)
    else:
        objs.append(ob)

# --- LP sleeves: colour, spine text and a small lean -----------------------
# Saturated spines (the rec6 / drec6 group, about 1 in 6 sleeves): bright
# red, cobalt, cream, orange. On the cover (drec) they are darker, so the
# coloured tabs stay the brightest things in the picture.
BRIGHT = [(0.62, 0.04, 0.03), (0.03, 0.12, 0.55), (0.75, 0.68, 0.52), (0.85, 0.28, 0.02)]

# Believable but made-up names (no real artists).
FIRST = ["Marla", "Otis", "June", "Desmond", "Ines", "Rafe", "Lottie", "Bram",
         "Cleo", "Hollis", "Nadia", "Ezra", "Wren", "Tobias", "Ada", "Silas",
         "Greta", "Milo", "Vera", "Jasper", "Odile", "Fenn", "Rosa", "Augustin"]
LAST = ["Vantreight", "Pellbrook", "Harrowgate", "Quillon", "Ashdown",
        "Lindqvist", "Fenwick", "Draycott", "Marchetti", "Okafor-Hale",
        "Strandberg", "Wilde-Ferris", "Tamberlin", "Kessick", "Moraine",
        "Delacourt", "Brannagh", "Holloway-Pike", "Szabian", "Corriveau"]
BANDS = ["The Velvet Hinges", "Glass Orchard", "Northbound Static",
         "The Tin Cathedrals", "Hollow Pines Trio", "Copper Saints",
         "Lantern Field", "The Quiet Engines", "Saltmarsh Radio",
         "Neon Harbour", "The Marigold Fires", "Low Orbit Choir",
         "Brass Meridian", "The Wednesday Kites", "Driftwood Assembly",
         "Paper Moth", "Sundial Club", "The Amber Satellites",
         "Kestrel & Vane", "The Slow Ferries"]
TITLES = ["Night Ferry", "Blue Hours", "Coastal Weather", "Second Window",
          "Slow Bloom", "Field Recordings", "Small Hours Again", "Paper Suns",
          "Southbound", "Live at the Corn Exchange", "Greatest Hits",
          "Volume II", "Midnight Kitchen", "Orange Groves", "Cold Radio",
          "Velvet Weather", "Highway Hymns", "Half Light", "Tidewater",
          "The Lamplit Year", "Sessions 1974", "Harbour Lights", "Low Tide Waltz",
          "Postcards from Nowhere", "Stillwater", "Ninth Floor", "Amber Static"]
TITLE_A = ["Quiet", "Northern", "Paper", "Velvet", "Electric", "Slow", "Lonely",
           "Copper", "Winter", "Golden", "Hidden", "Borrowed", "Faded", "Late"]
TITLE_B = ["Rooms", "Harbours", "Engines", "Gardens", "Signals", "Rivers",
           "Mornings", "Weather", "Satellites", "Postcards", "Streets", "Hymns"]
# a deck of names and titles, each used once per picture (until it runs out)
_deck_rng = random.Random(1972)
_solo = [f"{f} {l}" for f in FIRST for l in LAST]
_bands = list(BANDS)
_deck_rng.shuffle(_solo)
_deck_rng.shuffle(_bands)
# about 1 in 4 are band names
ARTISTS = [n for i in range(len(_bands)) for n in (_bands[i], *_solo[i * 3:i * 3 + 3])] \
    + _solo[len(_bands) * 3:]
ALL_TITLES = TITLES + [f"{x} {y}" for x in TITLE_A for y in TITLE_B]
_deck_rng.shuffle(ALL_TITLES)


def load_font():
    for f in (r"C:\Windows\Fonts\framd.ttf", r"C:\Windows\Fonts\arialbd.ttf",
              "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"):
        if os.path.exists(f):
            return bpy.data.fonts.load(f)
    return None  # Blender's own font


SPINE_FONT = load_font()
text_mat = bpy.data.materials.new("spine_text")
text_mat.use_nodes = True
_tb = text_mat.node_tree.nodes["Principled BSDF"]
_tb.inputs["Roughness"].default_value = 0.55
text_mat.node_tree.links.new(
    text_mat.node_tree.nodes.new("ShaderNodeObjectInfo").outputs["Color"],
    _tb.inputs["Base Color"])


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def spine_text(body, cap, at, up_offset):
    """Flat text on the spine face (+x), running from the top down. Text
    x = world -z (down the spine), text y = world +y, normal = world +x."""
    cu = bpy.data.curves.new("spine", "FONT")
    cu.body = body
    if SPINE_FONT:
        cu.font = SPINE_FONT
    cu.size = cap / 0.72          # cap height is about 0.72 of the em size
    cu.align_x = "LEFT"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("spine", cu)
    bpy.context.collection.objects.link(ob)
    rot = Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0))).to_4x4()
    ob.matrix_world = Matrix.Translation(at + Vector((0, up_offset, 0))) @ rot
    ob.data.materials.append(text_mat)
    return ob


def stage_sleeve(ob, key, index):
    rng = random.Random(zlib.crc32(f"{key}/{index}".encode()))
    dark_scene = key.startswith("drec")
    base = MATERIALS[key][0]
    if key.endswith("6"):
        base = rng.choice(BRIGHT)
        if dark_scene:
            base = tuple(c * 0.45 for c in base)
    # each sleeve its own shade of its group colour
    h, s_, v = colorsys.rgb_to_hsv(*base)
    h = (h + rng.uniform(-0.04, 0.04)) % 1
    s_ = min(1, s_ * rng.uniform(0.7, 1.3))
    v = v * rng.uniform(0.6, 1.25) if not key.endswith("6") else v * rng.uniform(0.85, 1.1)
    col = colorsys.hsv_to_rgb(h, s_, v)
    ob.color = (*col, 1)

    vs = [ob.matrix_world @ p.co for p in ob.data.vertices]
    x1 = max(p.x for p in vs)
    y0, y1 = min(p.y for p in vs), max(p.y for p in vs)
    z0, z1 = min(p.z for p in vs), max(p.z for p in vs)
    t = (y1 - y0) * 1000          # spine thickness, mm
    parts = [ob]
    if t >= 2.5:
        artist = ARTISTS[index % len(ARTISTS)]
        title = ALL_TITLES[index % len(ALL_TITLES)]
        if luminance(col) < 0.12:   # light print on dark sleeves
            ink = (0.13, 0.125, 0.11) if dark_scene else (0.62, 0.60, 0.54)
            ink = tuple(c * rng.uniform(0.8, 1.1) for c in ink)
        else:                       # dark print on light sleeves
            ink = tuple(c * 0.12 for c in col)
        top = z1 - rng.uniform(0.012, 0.045)        # 12-45 mm from the top
        at = Vector((x1 + 0.00005, (y0 + y1) / 2, top))
        if t >= 8:
            cap = min(5.0, max(3.0, (t - 2) / 3.2))  # two lines, 3-5 mm caps
            gap = cap * 0.85
            for body, off in ((artist.upper(), +gap), (title.upper(), -gap)):
                parts.append(spine_text(body, cap / 1000, at, off / 1000))
        else:
            cap = min(3.0, max(1.4, t * 0.5))      # one line on thin spines
            parts.append(spine_text(f"{artist.upper()}  \u00b7  {title.upper()}",
                                    cap / 1000, at, 0))
        for p_ in parts[1:]:
            p_.color = (*ink, 1)
    # lean: a turn of up to 1.5 degrees around the vertical axis through the
    # middle of the spine, so the spine stays where it stands
    pivot = Vector((x1, (y0 + y1) / 2, 0))
    turn = (Matrix.Translation(pivot)
            @ Matrix.Rotation(math.radians(rng.uniform(-1.5, 1.5)), 4, "Z")
            @ Matrix.Translation(-pivot))
    for p_ in parts:
        p_.matrix_world = turn @ p_.matrix_world
    return parts


_sleeves = [o for o in objs if o.active_material and
            o.active_material.name.split(".")[0].startswith(("rec", "drec"))]
for _i, _o in enumerate(sorted(_sleeves, key=lambda o: (o.active_material.name,
                                                       round(min((o.matrix_world @ v.co).y for v in o.data.vertices), 5)))):
    objs.extend(stage_sleeve(_o, _o.active_material.name.split(".")[0], _i)[1:])

lo = Vector((min(min((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in objs),
             min(min((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in objs),
             min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)))
hi = Vector((max(max((o.matrix_world @ Vector(c)).x for c in o.bound_box) for o in objs),
             max(max((o.matrix_world @ Vector(c)).y for c in o.bound_box) for o in objs),
             max(max((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)))
size = (hi - lo).length

# --- floor ------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, lo.z - 0.0005))
floor = bpy.context.object
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.62, 0.60, 0.57, 1)
fb.inputs["Roughness"].default_value = 0.8
floor.data.materials.append(fm)

if a.room:
    # plain matte floor and an off-white wall just behind the scene
    fb.inputs["Base Color"].default_value = (0.42, 0.40, 0.37, 1)
    fb.inputs["Roughness"].default_value = 0.9
    set_input(fb, ["Specular IOR Level", "Specular"], 0.2)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(lo.x - 0.03, 0, lo.z + 10),
                                     rotation=(0, math.pi / 2, 0))
    wall = bpy.context.object
    wm = bpy.data.materials.new("wall")
    wm.use_nodes = True
    wb = wm.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.72, 0.71, 0.68, 1)
    wb.inputs["Roughness"].default_value = 0.95
    set_input(wb, ["Specular IOR Level", "Specular"], 0.1)
    wall.data.materials.append(wm)

# --- world: soft grey studio ------------------------------------------------
world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.80, 0.82, 0.86, 1)
bg.inputs["Strength"].default_value = 0.15
if a.room:
    bg.inputs["Color"].default_value = (0.85, 0.85, 0.85, 1)  # neutral, no tint
    bg.inputs["Strength"].default_value = 0.25

# --- lights: key (soft shadows), fill, rim ---------------------------------
center = Vector(a.center) * 0.001 if a.center else (lo + hi) / 2


def area_light(name, offset, power, sz):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = power * (size / 0.5) ** 2
    ld.size = sz * size
    lo_ = bpy.data.objects.new(name, ld)
    scene.collection.objects.link(lo_)
    lo_.location = center + Vector(offset) * size
    lo_.rotation_euler = (center - lo_.location).to_track_quat("-Z", "Y").to_euler()


if a.room:
    # a soft "window" at the upper left, low enough to rake across the
    # raised letters so they read in a thumbnail; a weak fill from the
    # camera side; no rim light (no halos)
    area_light("window", a.window[:3], 16, a.window[3])
    area_light("fill", (1.4, 0.6, 0.4), 2.0, 1.5)
else:
    area_light("key", (1.2, -0.8, 1.6), 18, 0.5)
    area_light("fill", (-0.6, -1.4, 0.6), 2.5, 1.2)
    area_light("rim", (-1.0, 1.2, 1.2), 10, 0.5)

# --- camera -----------------------------------------------------------------
cam_d = bpy.data.cameras.new("cam")
cam_d.lens = a.lens
cam = bpy.data.objects.new("cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
direction = Vector(a.dir).normalized()
if a.dist:
    dist = a.dist * 0.001
else:
    # fit the bounding sphere in the frame
    fov = 2 * math.atan(18 / a.lens)  # vertical, 36 mm sensor width, 4:3
    dist = (size / 2) / math.sin(fov / 2) * 0.95
cam.location = center + direction * dist
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_d.clip_start = 0.001
cam_d.clip_end = 100
if a.dof:
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = dist
    cam_d.dof.aperture_fstop = a.dof

# --- render settings --------------------------------------------------------
def pick_device(want):
    """Turn on the best GPU backend Blender offers; OptiX first for NVIDIA RTX."""
    if want == "CPU":
        return "CPU"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try:
            prefs.compute_device_type = backend
        except TypeError:
            continue  # backend not in this build
        prefs.get_devices()
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == backend
            print("render device:", backend, "/", ", ".join(d.name for d in gpus))
            return "GPU"
    if want == "GPU":
        sys.exit("--device GPU: Blender found no usable GPU")
    print("render device: CPU (no GPU found)")
    return "CPU"


scene.render.engine = "CYCLES"
scene.cycles.device = pick_device(a.device)
scene.cycles.samples = a.samples
scene.cycles.use_denoising = True  # turned off below if this build lacks OIDN
try:
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
except TypeError:
    pass
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.02
scene.cycles.max_bounces = 6
scene.render.resolution_x, scene.render.resolution_y = a.size
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = a.view
except TypeError:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = a.exposure
try:
    scene.view_settings.look = a.look
except TypeError:
    scene.view_settings.look = "None"
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.abspath(a.out)
try:
    bpy.ops.render.render(write_still=True)
except RuntimeError as e:
    # e.g. Ubuntu's Blender package is built without OpenImageDenoise
    if "Denoise" not in str(e):
        raise
    print("no OpenImageDenoise in this Blender build: rendering without denoising")
    scene.cycles.use_denoising = False
    bpy.ops.render.render(write_still=True)
