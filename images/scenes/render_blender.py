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
ap.add_argument("--sweep", action="store_true",
                help="studio sweep: the floor curves up into a wall behind the scene "
                     "(no horizon line)")
ap.add_argument("--front-fill", type=float, default=0,
                help="extra soft light from the camera side (power), to light the "
                     "inside of the shelf")
ap.add_argument("--room", action="store_true",
                help="plain living-room look: off-white wall behind the scene, matte "
                     "floor, neutral light, one big soft window light from the upper "
                     "left, a weak fill and no rim light (for the Printables cover)")
ap.add_argument("--window", nargs=4, type=float, default=[0.35, -1.5, 0.9, 0.8],
                help="--room only: window light offset x y z and size (x scene size)")
ap.add_argument("--kelvin", type=float, nargs=2, default=[6000, 5500],
                metavar=("KEY", "FILL"),
                help="colour temperature of the key light and of the fill / "
                     "ambient light (the shadows); 0 0 = neutral white")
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



def _kelvin_srgb(k):
    """Approximate colour of a black body at k kelvin, sRGB 0..1
    (Tanner Helland's fit)."""
    t = k / 100
    r = 1.0 if t <= 66 else min(1, 1.2929 * (t - 60) ** -0.1332)
    g = (min(1, 0.3901 * math.log(t) - 0.6318) if t <= 66
         else min(1, 1.1299 * (t - 60) ** -0.0755))
    b = 1.0 if t >= 66 else (0.0 if t <= 19 else
                            min(1, 0.5432 * math.log(t - 10) - 1.1963))
    return r, g, b


def light_colour(k):
    """Linear light colour for k kelvin, white balanced to 6500 K, so the
    picture only looks as warm as the difference. 0 = neutral white."""
    if not k:
        return (1.0, 1.0, 1.0)
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    c = [lin(x) for x in _kelvin_srgb(k)]
    w = [lin(x) for x in _kelvin_srgb(6500)]
    c = [x / y for x, y in zip(c, w)]
    return tuple(x / max(c) for x in c)


KEY_COLOUR = light_colour(a.kelvin[0])
FILL_COLOUR = light_colour(a.kelvin[1])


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
         "Greta", "Milo", "Vera", "Jasper", "Odile", "Fenn", "Rosa", "Augustin",
         "Harriet", "Leon", "Maud", "Cyrus", "Ottilie", "Ruben", "Elsa", "Barnaby",
         "Iris", "Callum", "Petra", "Hugo", "Linnea", "Dorian", "Thea", "Ansel",
         "Mabel", "Casimir", "Selma", "Rory", "Juno", "Emil", "Delphine", "Ivo"]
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
TITLE_ADJ = ["Quiet", "Northern", "Paper", "Velvet", "Electric", "Slow", "Lonely",
             "Copper", "Winter", "Golden", "Hidden", "Borrowed", "Faded", "Late",
             "Silver", "Sunday", "Distant", "Wild", "Tender", "Restless", "Hollow",
             "Burning", "Bright", "Secret", "Wooden", "Glass", "Little", "Endless",
             "Crooked", "Gentle", "Salt", "Midnight", "Static", "Open", "Green",
             "Second", "Broken", "Lucky", "Weightless", "Patient"]
TITLE_NOUN = ["Rooms", "Harbours", "Engines", "Gardens", "Signals", "Rivers",
              "Mornings", "Weather", "Satellites", "Postcards", "Streets", "Hymns",
              "Lanterns", "Orchards", "Bridges", "Letters", "Islands", "Seasons",
              "Mirrors", "Highways", "Stations", "Fields", "Windows", "Rain",
              "Hearts", "Bells", "Machines", "Shores", "Echoes", "Kingdoms",
              "Embers", "Valleys", "Dances", "Canyons", "Lullabies", "Horizons",
              "Ballrooms", "Summers", "Engravings", "Tides"]
SKIP_WORDS = {"THE", "&", "AT", "FROM", "OF", "AND", "A", "II", "\u00b7"}


def word_ok(text, used, limit=2):
    """True if no word of text is already used limit times in this picture."""
    return all(used.get(w, 0) < limit for w in text.upper().split() if w not in SKIP_WORDS)


def use_words(text, used):
    for w in text.upper().split():
        if w not in SKIP_WORDS:
            used[w] = used.get(w, 0) + 1


# Names are filed like in a real collection: each sleeve behind a divider
# has an artist of that divider's letter (solo artists by last name, bands
# without "The"), sorted, and "0-9" names before the first divider.
SURNAMES = {
    "A": ["Ashdown", "Abernathy", "Alcott-Vane", "Ambrose", "Arkwell", "Aldine",
          "Averill", "Antrobus", "Ashcombe"],
    "B": ["Brannagh", "Bellcourt", "Birchall", "Bramwell", "Bouchard",
          "Brightling", "Baskerfield", "Blythe-Moss"],
    "C": ["Corriveau", "Calderwood", "Carrow", "Chessington", "Cleaver-Lund",
          "Coldridge", "Crane-Whitlow"],
    "D": ["Draycott", "Delacourt", "Dunmore", "Devereaux", "Drummelow", "Dalby"],
    "E": ["Elsworth", "Everleigh", "Eastwick", "Edevane", "Ellacott", "Emberly"],
    "F": ["Fenwick", "Farrow-Lee", "Fairclough", "Ferrante", "Fallowes"],
    "G": ["Greaves", "Gallander", "Gilchrist-Hay", "Goodwin-Pell", "Garrick"],
    "H": ["Harrowgate", "Holloway-Pike", "Hensleigh", "Haverford", "Hollis"],
}
LETTER_BANDS = {
    "A": ["The Amber Satellites", "Ashgrove Static", "Anchor & Kite"],
    "B": ["Brass Meridian", "The Blue Ferries", "Birch Choir"],
    "C": ["Copper Saints", "The Coastline Club", "Cinder Radio"],
    "D": ["Driftwood Assembly", "The Dovetails", "Dusk Parade"],
    "E": ["The Echo Gardens", "Ember Lane", "Eastbound Trio"],
    "F": ["Field Lanterns", "The Foxglove Hours"],
    "G": ["Glass Orchard", "The Gull Choir"],
    "H": ["Hollow Pines Trio", "Harbour Static"],
}
NUMBERS = ["2", "3", "4", "7", "9", "10", "12", "19", "22", "40", "99", "100", "808"]
NUMBER_NOUNS = ["Pine Street", "Ghosts", "Weeks North", "Kites", "Harbour Road",
                "Sparrows", "Miles", "Doors", "Comets", "Pianos", "Strangers",
                "Ravens", "Candles", "Sisters", "Tigers", "Ladders"]


def filing_key(name):
    if name[0].isdigit():
        return (0, int(name.split()[0]), name)
    if name.startswith("The ") or " " not in name or "&" in name or name in sum(LETTER_BANDS.values(), []):
        return (1, name.removeprefix("The ").upper(), name)
    return (1, name.split()[-1].upper(), name)


def names_for(letter, n, rng, used):
    """n different artist names filed under letter ("#" = numbers), sorted;
    no word more than twice in the picture (used counts the words)."""
    if letter == "#":
        pool = [f"{x} {y}" for x in NUMBERS for y in NUMBER_NOUNS]
    else:
        sur = SURNAMES.get(letter) or [
            letter + v + e for v in ("ar", "el", "or", "an", "ess")
            for e in ("wood", "ley", "combe", "ford", "ridge")]
        pool = ([f"{f} {l}" for f in FIRST for l in sur]
                + LETTER_BANDS.get(letter, []) * 6)   # bands: about 1 in 4
    rng.shuffle(pool)
    out = []
    for limit in (2, 3, 99):          # relax only if the pool runs out
        for name in pool:
            if name not in out and word_ok(name, used, limit):
                out.append(name)
                use_words(name, used)
            if len(out) == n:
                return sorted(out, key=filing_key)
    return sorted(out, key=filing_key)


def title_for(rng, used):
    cands = TITLES + [f"{x} {y}" for x in TITLE_ADJ for y in TITLE_NOUN]
    for limit in (2, 3, 99):
        for _ in range(400):
            t = rng.choice(cands)
            if word_ok(t, used, limit):
                use_words(t, used)
                return t
    return rng.choice(cands)





def load_fonts():
    """Spine fonts in several weights and styles; Blender's own font if none."""
    names = ["framd.ttf", "arialbd.ttf", "arial.ttf", "segoeuil.ttf", "seguisb.ttf",
             "bahnschrift.ttf", "georgia.ttf", "cambriab.ttf"]
    dirs = [r"C:\Windows\Fonts", "/System/Library/Fonts/Supplemental",
            "/usr/share/fonts/truetype/liberation"]
    out = [bpy.data.fonts.load(os.path.join(d, n)) for d in dirs for n in names
           if os.path.exists(os.path.join(d, n))]
    return out or [None]


SPINE_FONTS = load_fonts()
text_mat = bpy.data.materials.new("spine_text")
text_mat.use_nodes = True
_tb = text_mat.node_tree.nodes["Principled BSDF"]
_tb.inputs["Roughness"].default_value = 0.55
text_mat.node_tree.links.new(
    text_mat.node_tree.nodes.new("ShaderNodeObjectInfo").outputs["Color"],
    _tb.inputs["Base Color"])


def luminance(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def spine_text(body, cap, at, up_offset, font=None):
    """Flat text on the spine face (+x), running from the top down. Text
    x = world -z (down the spine), text y = world +y, normal = world +x."""
    cu = bpy.data.curves.new("spine", "FONT")
    cu.body = body
    if font:
        cu.font = font
    cu.size = cap / 0.72          # cap height is about 0.72 of the em size
    cu.align_x = "LEFT"
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new("spine", cu)
    bpy.context.collection.objects.link(ob)
    rot = Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0))).to_4x4()
    ob.matrix_world = Matrix.Translation(at + Vector((0, up_offset, 0))) @ rot
    ob.data.materials.append(text_mat)
    return ob


def stage_sleeve(ob, key, index, artist, title):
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
        font = rng.choice(SPINE_FONTS)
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
                parts.append(spine_text(body, cap / 1000, at, off / 1000, font))
        else:
            cap = min(3.0, max(1.4, t * 0.5))      # one line on thin spines
            parts.append(spine_text(f"{artist.upper()}  \u00b7  {title.upper()}",
                                    cap / 1000, at, 0, font))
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


def _key(o):
    return o.active_material.name.split(".")[0] if o.active_material else ""


def _mid_y(o):
    ys = [(o.matrix_world @ v.co).y for v in o.data.vertices]
    return (min(ys) + max(ys)) / 2


_sleeves = [o for o in objs if _key(o).startswith(("rec", "drec"))]
# divider bodies (not the letter parts); the k-th divider from the left
# (-y) has letter A + k, as in every scene
_dividers = sorted(_mid_y(o) for o in objs
                   if _key(o) in ("orange", "black", "blue", "green", "yellow", "red"))
_groups = {}
for _o in _sleeves:
    _groups.setdefault(sum(_mid_y(_o) > d for d in _dividers), []).append(_o)
_artist = {}
_title = {}
_used_words = {}
_name_rng = random.Random(1966)
for _g, _members in sorted(_groups.items()):
    _members.sort(key=_mid_y)
    if _g == 0:
        _letters = ["#"] * len(_members)
    elif _g < len(_dividers):
        _letters = [chr(64 + _g)] * len(_members)
    else:
        # after the last divider: its letter, then the next letters
        _chunk = max(4, math.ceil(len(_members) / 4))
        _letters = [chr(64 + _g + i // _chunk) for i in range(len(_members))]
    _names = {L: names_for(L, _letters.count(L), _name_rng, _used_words)
              for L in sorted(set(_letters))}
    _used = {L: 0 for L in _names}
    for _o, L in zip(_members, _letters):
        _artist[_o.name] = _names[L][_used[L]]
        _used[L] += 1
for _o in sorted(_sleeves, key=_mid_y):
    _title[_o.name] = title_for(_name_rng, _used_words)

for _i, _o in enumerate(sorted(_sleeves, key=lambda o: (o.active_material.name,
                                                       round(min((o.matrix_world @ v.co).y for v in o.data.vertices), 5)))):
    objs.extend(stage_sleeve(_o, _key(_o), _i, _artist[_o.name], _title[_o.name])[1:])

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

if a.sweep:
    # replace the flat floor by a sweep: flat under the scene, then a smooth
    # quarter circle up into a wall behind it, seen from the camera side
    import bmesh
    bpy.data.objects.remove(floor)
    back = Vector((-a.dir[0], -a.dir[1], 0)).normalized()   # away from the camera
    side = Vector((-back.y, back.x, 0))
    c0 = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z - 0.0005))
    start = max((hi - lo).x, (hi - lo).y) * 0.9 + 0.15     # curve starts behind the scene
    radius = 0.9
    prof = [(-6.0, 0.0), (start, 0.0)]
    prof += [(start + radius * math.sin(t * math.pi / 2 / 24),
              radius - radius * math.cos(t * math.pi / 2 / 24)) for t in range(1, 25)]
    prof += [(start + radius, 6.0)]
    bm = bmesh.new()
    rows = []
    for s_, z_ in prof:
        p0 = c0 + back * s_ + Vector((0, 0, z_))
        rows.append([bm.verts.new(p0 + side * w) for w in (-8.0, 8.0)])
    for r0, r1 in zip(rows, rows[1:]):
        bm.faces.new((r0[0], r0[1], r1[1], r1[0]))
    me = bpy.data.meshes.new("cyc")
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    floor = bpy.data.objects.new("cyc", me)
    scene.collection.objects.link(floor)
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
bg.inputs["Color"].default_value = (*[c * f for c, f in zip((0.80, 0.82, 0.86), FILL_COLOUR)], 1)
bg.inputs["Strength"].default_value = 0.15
if a.room:
    bg.inputs["Color"].default_value = (*[0.85 * f for f in FILL_COLOUR], 1)
    bg.inputs["Strength"].default_value = 0.25

# --- lights: key (soft shadows), fill, rim ---------------------------------
center = Vector(a.center) * 0.001 if a.center else (lo + hi) / 2


def area_light(name, offset, power, sz, colour=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.color = colour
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
    area_light("window", a.window[:3], 16, a.window[3], KEY_COLOUR)
    area_light("fill", (1.4, 0.6, 0.4), 2.0, 1.5, FILL_COLOUR)
else:
    area_light("key", (1.2, -0.8, 1.6), 18, 0.5, KEY_COLOUR)
    area_light("fill", (-0.6, -1.4, 0.6), 2.5, 1.2, FILL_COLOUR)
    area_light("rim", (-1.0, 1.2, 1.2), 10, 0.5, FILL_COLOUR)
if a.front_fill:
    # big soft light just above the camera: lights the inside of the shelf
    # and puts a soft highlight on the tabs
    _d = Vector(a.dir).normalized()
    area_light("front", tuple(_d * 1.6 + Vector((0, 0, 0.5))), a.front_fill, 1.2,
               FILL_COLOUR)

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
