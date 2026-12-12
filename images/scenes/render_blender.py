# Render README pictures in Blender (Cycles) with soft lights and shadows.
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
#
# Normally started by render.py. By hand:
#   blender -b -P render_blender.py -- --out pic.png \
#       --dir 1 -0.6 0.7 [--center x y z --dist d] [--device GPU] part1.stl ...
# The material of each STL comes from the end of its file name
# (..._orange.stl, ..._bed.stl, ...). Sizes are in mm.
import argparse
import math
import os
import sys

import bpy
from mathutils import Vector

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
       "blue", "green", "yellow", "red"}
# Galaxy-black PLA: black with small glittering flakes.
GALAXY = {"black", "black_dark"}

MATERIALS = {
    # name: (base colour, roughness, metallic)
    # Prusament-like "Prusa Orange" (about sRGB #F96A18) and "Galaxy Black"
    "orange": ((0.95, 0.145, 0.009), 0.45, 0.0),
    "orange_dark": ((0.70, 0.10, 0.006), 0.50, 0.0),
    "black": ((0.012, 0.012, 0.014), 0.45, 0.0),
    "black_dark": ((0.008, 0.008, 0.009), 0.50, 0.0),
    # more divider colours for the cover: like plain PLA, not neon
    "blue": ((0.02, 0.17, 0.72), 0.45, 0.0),
    "green": ((0.10, 0.55, 0.15), 0.45, 0.0),
    "yellow": ((0.95, 0.70, 0.05), 0.45, 0.0),
    "red": ((0.80, 0.08, 0.06), 0.45, 0.0),
    "bed": ((0.02, 0.02, 0.025), 0.4, 0.0),
    # LP sleeves: muted mid tones, so both orange and black flags stand out
    "rec0": ((0.30, 0.29, 0.26), 0.6, 0.0),
    "rec1": ((0.24, 0.26, 0.28), 0.6, 0.0),
    "rec2": ((0.28, 0.24, 0.22), 0.6, 0.0),
    # dark, muted sleeves for the cover, so the coloured flags pop
    "drec0": ((0.045, 0.045, 0.048), 0.6, 0.0),
    "drec1": ((0.07, 0.065, 0.06), 0.6, 0.0),
    "drec2": ((0.05, 0.055, 0.065), 0.6, 0.0),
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
    objs.append(ob)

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
