"""Reproduce the second input view or review the assembled Skye rig."""

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
SOURCE = ROOT / "inputs/skye/intermediate/rodin/3d-modeling"


def raw(kind):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(SOURCE / kind / f"skye-{kind}-pbr-detail-10.glb"))

    camera = bpy.data.cameras.new("Review")
    scene.camera = bpy.data.objects.new("Back", camera)
    scene.collection.objects.link(scene.camera)
    return scene


def rear_input(dest):
    from _internal.rodin_hair import selection_image

    scene = raw("body")
    # This specific image predates the PBR exports: preserve the Rodin input.
    model = next(o for o in scene.objects if o.type == "MESH")
    tree = model.active_material.node_tree
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = selection_image(SOURCE / "body/skye-body-pbr-detail-10.glb")
    shader = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(tex.outputs["Color"], shader.inputs["Color"])
    tree.links.new(shader.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    camera = scene.camera.data
    camera.type, camera.ortho_scale = "ORTHO", 0.395
    scene.camera.location = (0, 3, 1.72)
    scene.camera.rotation_euler = (math.pi / 2, 0, math.pi)
    scene.world = bpy.data.worlds.new("Backdrop")
    scene.world.color = (0.55, 0.43, 0.37)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(dest / "skye-neutral-back-source.png")
    bpy.ops.render.render(write_still=True)


def review(optix, dest):
    from _internal.bench.capture import CENTER, orbit, studio
    from _internal.characters import FULL_BODY

    def shoot(scene, path, yaw, center, scale):
        orbit(scene.camera, yaw, 0)
        scene.camera.location += Vector(center) - CENTER
        scene.camera.data.ortho_scale = scale
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

    bpy.ops.wm.open_mainfile(filepath=str(FULL_BODY["skye"]), use_scripts=False)
    scene = bpy.context.scene
    folder = dest / "Media/images/skye/assembly"
    folder.mkdir(parents=True, exist_ok=True)
    studio(scene, optix, actor="skye")
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 768
    for title, yaw in (("face", 0), ("quarter", 40), ("profile", -86)):
        shoot(scene, folder / f"assembled-{title}.png", yaw, (0, 0, 1.683), 0.495)
    scene.render.resolution_x, scene.render.resolution_y = 600, 960
    for title, yaw in (("front", 0), ("back", 180)):
        shoot(scene, folder / f"assembled-{title}.png", yaw, (0, 0, 0.95), 2.05)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["rear-input", "review"])
    parser.add_argument("--optix", action="store_true")
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.operation == "rear-input":
        rear_input((args.dest or ROOT / "scratch/skye-rear").resolve())
    else:
        review(args.optix, (args.dest or ROOT / "benchmark").resolve())
