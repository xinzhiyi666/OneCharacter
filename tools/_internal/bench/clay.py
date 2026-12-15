"""Render five unit irradiance passes on an independent, synthetic face proxy."""

import sys
from math import exp
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from _internal.bench.capture import CENTER, orbit, studio
from _internal.bench.lighting import BASIS_SCALE, LIGHT_BASIS, STUDIO
from _internal.bench.protocol import EYE_LINE_PX, OUTER_EYE_SPAN_PX, SIZE

# Synthetic outer corners, not pupil centres, correspond to landmarks 33 and 263.
SOCKET_X = 0.40
SOCKET_Z = 0.16
HALF_EYE_WIDTH_M = 0.0134
HEAD_RX, HEAD_RZ = 0.079, 0.112


def clay_head():
    # Fixed dimensions in metres. No imported mesh, texture or candidate landmarks.
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=128, location=CENTER)
    obj = bpy.context.object
    for v in obj.data.vertices:
        x, y, z = v.co
        nose = 0.018 * exp(-((x / 0.19) ** 2 + ((z + 0.07) / 0.24) ** 2))
        socket = 0.006 * exp(-(((abs(x) - SOCKET_X) / 0.24) ** 2 + ((z - SOCKET_Z) / 0.14) ** 2))
        v.co = (HEAD_RX * x * (1 + 0.15 * min(0, z)), 0.09 * y + max(0, -y) * (socket - nose), HEAD_RZ * z)
    bpy.ops.object.shade_smooth()
    mat = bpy.data.materials.new("Uniform clay")
    mat.use_nodes = True
    tree = mat.node_tree
    shader = tree.nodes.new("ShaderNodeBsdfDiffuse")
    shader.inputs["Color"].default_value = (0.50, 0.50, 0.50, 1)
    tree.links.new(shader.outputs[0], tree.nodes["Material Output"].inputs["Surface"])
    obj.data.materials.append(mat)


def render_basis():
    for name, *_ in LIGHT_BASIS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        clay_head()
        scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        scene.collection.objects.link(scene.camera)
        weights = {key: BASIS_SCALE if key == name else 0.0 for key, *_ in LIGHT_BASIS}
        studio(scene, False, weights=weights)
        orbit(scene.camera, 0, 0)
        # Map the clay corners to the same pixel centres as references.framing.
        m_per_px = 2 * (HEAD_RX * SOCKET_X + HALF_EYE_WIDTH_M) / OUTER_EYE_SPAN_PX
        scene.camera.data.ortho_scale = m_per_px * SIZE
        scene.camera.location.x -= 0.5 * m_per_px
        scene.camera.location.z += HEAD_RZ * SOCKET_Z - (SIZE / 2 - 0.5 - EYE_LINE_PX) * m_per_px
        scene.render.resolution_x = scene.render.resolution_y = SIZE
        scene.cycles.samples = 48
        scene.cycles.use_denoising = False
        scene.render.film_transparent = True
        scene.view_settings.view_transform = "Raw"
        scene.render.image_settings.color_mode = "BW"
        scene.render.image_settings.color_depth = "16"
        scene.render.filepath = str(STUDIO / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render_basis()
