"""Reproduce the second input view or review the raw and assembled Skye meshes."""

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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["rear-input"])
    parser.add_argument("--optix", action="store_true")
    parser.add_argument("--dest", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.operation == "rear-input":
        rear_input((args.dest or ROOT / "scratch/skye-rear").resolve())
