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
ap.add_argument("stls", nargs="+")
a = ap.parse_args(argv)

MATERIALS = {
    # name: (base colour, roughness, metallic)
    "orange": ((0.90, 0.30, 0.05), 0.45, 0.0),
    "orange_dark": ((0.70, 0.20, 0.03), 0.50, 0.0),
    "blue": ((0.05, 0.30, 0.85), 0.45, 0.0),
    "bed": ((0.02, 0.02, 0.025), 0.4, 0.0),
    "rec0": ((0.03, 0.03, 0.03), 0.6, 0.0),
    "rec1": ((0.35, 0.16, 0.07), 0.6, 0.0),
    "rec2": ((0.10, 0.20, 0.33), 0.6, 0.0),
    "white": ((0.85, 0.85, 0.83), 0.55, 0.0),
    "white_dark": ((0.72, 0.72, 0.70), 0.55, 0.0),
    "brass": ((0.80, 0.60, 0.20), 0.25, 1.0),
    "steel": ((0.60, 0.60, 0.62), 0.30, 1.0),
    "dark": ((0.05, 0.05, 0.05), 0.5, 0.0),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name):
    col, rough, metal = MATERIALS.get(name, ((0.7, 0.7, 0.7), 0.5, 0.0))
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*col, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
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
        p.use_smooth = False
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

# --- world: soft grey studio ------------------------------------------------
world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.80, 0.82, 0.86, 1)
bg.inputs["Strength"].default_value = 0.2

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


area_light("key", (1.2, -0.8, 1.6), 18, 0.5)
area_light("fill", (-0.6, -1.4, 0.6), 4, 1.2)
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
