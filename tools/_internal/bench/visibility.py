"""Alpha-aware geometric passes for the diagnostic cameras (Blender 5)."""

from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np

from .capture import CENTER, WIDTH_M
from .readiness import MOUTH_HALF_WIDTH_M, RIM_OFFSETS_M, oral_metrics

# Zero is the clear value for the two Cycles index passes.
_HEAD, _ORAL, _OTHER = 1, 2, 3


def _render(scene, x, z, width, size):
    camera = scene.camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = width
    camera.rotation_euler = (pi / 2, 0, 0)
    camera.location = (x, -1.0, z)
    settings = scene.render
    settings.engine = "CYCLES"
    settings.resolution_x = settings.resolution_y = size
    settings.resolution_percentage = 100
    settings.use_compositing = True
    settings.use_sequencer = settings.use_persistent_data = settings.use_motion_blur = False
    settings.image_settings.file_format = "OPEN_EXR"
    settings.image_settings.color_depth = "32"
    settings.image_settings.color_mode = "RGB"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 0
    scene.cycles.transparent_max_bounces = 16
    layer = scene.view_layers[0]
    layer.use_pass_z = layer.use_pass_object_index = layer.use_pass_material_index = True
    layer.pass_alpha_threshold = 0.5

    # A geometric ray_cast hits disabled expression layers. Cycles skips surfaces
    # below the alpha threshold in all three passes, including driven Mix shaders.
    tree = scene.compositing_node_group
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.scene = scene
    rgb = tree.nodes.new("CompositorNodeCombineColor")
    for i, name in enumerate(("Depth", "Object Index", "Material Index")):
        tree.links.new(layers.outputs[name], rgb.inputs[i])
    tree.links.new(rgb.outputs[0], tree.nodes.new("NodeGroupOutput").inputs[0])
    with TemporaryDirectory() as temp:
        settings.filepath = str(Path(temp) / "visibility.exr")
        bpy.ops.render.render(scene=scene.name, write_still=True)
        image = bpy.data.images.load(settings.filepath, check_existing=False)
        try:
            rgba = np.empty(size * size * 4, np.float32)
            image.pixels.foreach_get(rgba)
            return rgba.reshape(size, size, 4)[:, :, :3]  # Blender stores rows bottom-up.
        finally:
            bpy.data.images.remove(image)


def _visible(rig, x, z, width, size):
    anatomy = rig.anatomy
    objects = [ob for ob in rig.scene.objects if ob.type == "MESH"]
    materials = rig.head.data.materials
    original = [(item, item.pass_index) for item in [*objects, *materials] if item]
    scene = rig.scene.copy()
    camera = bpy.data.cameras.new("Visibility")
    obj = bpy.data.objects.new("Visibility", camera)
    tree = bpy.data.node_groups.new("Visibility", "CompositorNodeTree")
    try:
        scene.collection.objects.link(obj)
        scene.camera = obj
        scene.compositing_node_group = tree
        for ob in objects:
            ob.pass_index = _HEAD if ob == rig.head else _ORAL if ob in anatomy.oral_objects else _OTHER
        for i, mat in enumerate(materials):
            if mat:
                mat.pass_index = (
                    _HEAD if i == anatomy.skin else _ORAL if i in anatomy.dental_slots else _OTHER
                )
        pixels = _render(scene, x, z, width, size)
    finally:
        for item, index in original:
            item.pass_index = index
        bpy.data.scenes.remove(scene)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.cameras.remove(camera)
        bpy.data.node_groups.remove(tree)
    depth, objects, materials = pixels.transpose(2, 0, 1)
    skin = (objects == _HEAD) & (materials == _HEAD)
    oral = (objects == _ORAL) | ((objects == _HEAD) & (materials == _ORAL))
    return depth, skin, oral, objects == _OTHER


def face_mask(rig, size):
    rig.set(rig.peaks[0])
    depth, skin, _, _ = _visible(rig, CENTER.x, CENTER.z, WIDTH_M, size)
    offset = (np.arange(size) + 0.5 - size / 2) * WIDTH_M / size
    z = CENTER.z + offset[:, None]
    inside = (abs(CENTER.x + offset) <= 0.065) & (z >= 1.62) & (z <= 1.81)
    return np.flipud(skin & inside & (depth > 0) & (depth < 1.0)).astype(np.uint8) * 255


def mouth(rig, x_mid, high, low):
    if high <= low:
        return dict(
            oral_cavity_pct=0.0,
            oral_depth_mm=None,
            oral_samples=0,
            oral_registered_hits=0,
            oral_overlay_hits=0,
            oral_jaw_delta_mm=None,
            oral_tongue_delta_mm=None,
        )
    pose = rig.peaks[2]
    rig.set(pose)
    z_mid = (high + low) / 2
    width, size = max(0.055, high - low + 0.018), 512

    def sample(nx, zs):
        xs = np.linspace(-MOUTH_HALF_WIDTH_M, MOUTH_HALF_WIDTH_M, nx)
        cols = np.floor((xs / width + 0.5) * size).astype(int)
        rows = np.floor(((np.asarray(zs) - z_mid) / width + 0.5) * size).astype(int)
        return np.ix_(rows, cols)

    depth, _, oral, other = _visible(rig, x_mid, z_mid, width, size)
    rim = sample(13, np.array([high, low]) + RIM_OFFSETS_M)
    region = sample(32, np.linspace(low, high, 24))
    base = depth[region]
    result = oral_metrics(depth[rim], base, oral[region], other[region])

    # A deep scanned surface need not respond to additional jaw or tongue inputs.
    # Record that distinction at the same rays, without adding a sixth gate.
    def response(channel, delta):
        if channel not in rig.channels:
            return None
        changed = pose.copy()
        i = rig.names.index(channel)
        changed[i] = min(1.0, pose[i] + delta)
        rig.set(changed)
        moved = _visible(rig, x_mid, z_mid, width, size)[0][region]
        common = (base > 0) & (base < 1) & (moved > 0) & (moved < 1)
        if not common.any():
            return None
        return round(float(np.median(np.abs(moved[common] - base[common]))) * 1000, 2)

    result["oral_jaw_delta_mm"] = response("jawOpen", 0.25)
    result["oral_tongue_delta_mm"] = response("tongueOut", 1.0)
    rig.set(pose)
    return result
