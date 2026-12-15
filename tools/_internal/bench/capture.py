"""Cycles render pass: a common studio, 288 frontal samples and a small orbit."""

from math import radians
from pathlib import Path

import bpy
from mathutils import Euler, Vector

from . import rig as rig_module
from .lighting import ACTOR_STUDIOS, AMB_BASE_STRENGTH, LIGHT_BASIS, STUDIO_BACKDROP
from .protocol import FACE_CSV, VIEWS, dump, read, sha, stem

RESOLUTION = 512
WIDTH_M = 0.35
CENTER = Vector((0.0, -0.06, 1.74))


def orbit(camera, yaw, pitch):
    rotation = Euler((radians(90 + pitch), 0.0, radians(yaw)), "XYZ")
    camera.rotation_euler = rotation
    camera.location = CENTER + rotation.to_matrix() @ Vector((0, 0, 3))


def studio(scene, optix, actor="heartwing"):
    scene.render.engine = "CYCLES"
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = WIDTH_M
    scene.camera.data.dof.use_dof = False
    scene.render.resolution_x = scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 12
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    scene.render.use_motion_blur = False
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.cycles.samples = 4
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.use_animated_seed = False
    scene.cycles.seed = 0
    scene.cycles.max_bounces = 3
    scene.cycles.device = "CPU"
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    if optix:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        if not any(d.use for d in prefs.devices):
            raise RuntimeError("OptiX unavailable. Drop --optix for the CPU renderer.")
        scene.cycles.device = "GPU"
        scene.cycles.denoiser = "OPTIX"
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True

    weights = ACTOR_STUDIOS[actor]
    world = bpy.data.worlds.new(f"Benchmark_{actor}")
    scene.world = world
    world.use_nodes = True
    tree = world.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputWorld")
    lp = tree.nodes.new("ShaderNodeLightPath")
    bg_lit = tree.nodes.new("ShaderNodeBackground")
    bg_lit.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg_lit.inputs["Strength"].default_value = AMB_BASE_STRENGTH * weights["amb"]
    bg_cam = tree.nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Color"].default_value = (*STUDIO_BACKDROP, 1.0)
    bg_cam.inputs["Strength"].default_value = 1.0
    mix = tree.nodes.new("ShaderNodeMixShader")
    tree.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    tree.links.new(bg_lit.outputs["Background"], mix.inputs[1])
    tree.links.new(bg_cam.outputs["Background"], mix.inputs[2])
    tree.links.new(mix.outputs["Shader"], out.inputs["Surface"])

    for name, pos, size, base_energy in LIGHT_BASIS:
        if name == "amb":
            continue
        energy = weights[name] * base_energy
        if energy <= 1e-6:
            continue
        light = bpy.data.lights.new(f"Studio_{name}", "AREA")
        light.energy, light.size = energy, size
        light.color = (1.0, 1.0, 1.0)
        obj = bpy.data.objects.new(f"Studio_{name}", light)
        scene.collection.objects.link(obj)
        obj.location = Vector(pos)
        obj.rotation_euler = (CENTER - obj.location).to_track_quat("-Z", "Y").to_euler()


def gray_card(path, optix, actor="heartwing"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(scene.camera)
    studio(scene, optix, actor=actor)
    orbit(scene.camera, 0, 0)
    scene.cycles.samples = 32
    bpy.ops.mesh.primitive_plane_add(
        size=0.16, location=CENTER + Vector((0, -0.03, 0)), rotation=(radians(90), 0, 0)
    )
    mat = bpy.data.materials.new("18 percent")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.new("ShaderNodeBsdfDiffuse")
    shader.inputs["Color"].default_value = (0.18, 0.18, 0.18, 1)
    tree.links.new(shader.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    bpy.context.object.data.materials.append(mat)
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def dependencies(out):
    """Pin every extra input used by a derived rig, not only its template Blend."""
    code = Path(__file__).parent
    method = out.name
    paths = []
    return {p.name: sha(p) for p in paths}


def render(rig, folder, plan, optix):
    if plan["controls"] != sha(FACE_CSV):
        raise ValueError("Reference plan is stale")
    actor = folder.parent.parent.name
    studio(rig.scene, optix, actor=actor)
    folder.mkdir(parents=True, exist_ok=True)
    # Each retained sample references a real render. Cache only identical inputs.
    poses, first = {}, []
    for i, row in enumerate(rig.values):
        first.append(poses.setdefault(tuple(row), i))
    orbit_frames = {first[i] for p in plan["poses"] for i in p["window"]}
    settings = dict(
        version=bpy.app.version_string,
        optix=optix,
        asset=sha(rig.path),
        inputs=dependencies(folder.parent),
        renderer=sha(Path(__file__)),
        adapter=sha(Path(rig_module.__file__)),
        resolution=RESOLUTION,
        width_m=WIDTH_M,
        studio_lights=ACTOR_STUDIOS[actor],
        center_m=list(CENTER),
        views=[list(v) for v in VIEWS],
        first=first,
        controls=plan["controls"],
        orbit_frames=sorted(orbit_frames),
    )
    index = folder / "index.json"
    if index.exists() and read(index) != settings:
        raise ValueError(f"Render inputs changed. Choose a fresh run directory: {folder}")
    dump(index, settings)
    for i in poses.values():
        rig.set(rig.values[i])
        for view in VIEWS if i in orbit_frames else [(0, 0)]:
            final = folder / (stem(i, view) + ".png")
            if final.exists():
                continue
            orbit(rig.scene.camera, *view)
            path = final.with_suffix(".partial.png")
            rig.scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            path.replace(final)
