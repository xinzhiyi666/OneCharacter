"""Static multi-mesh reference, explicitly not an animation method."""

import bpy
import numpy as np
from mathutils import Matrix

from ..pbr import convert_scene_to_pbr
from .capture import orbit, studio
from .lighting import settings as light_settings
from .protocol import INPUTS, SCANS, VIEWS, dump, render_dependencies, sha, stem


def import_scan(name):
    (path,) = (INPUTS / "heartwing/intermediate/rodin/3d-modeling" / name).glob("*.glb")
    bpy.ops.import_scene.gltf(filepath=str(path), merge_vertices=True)
    (mesh,) = [o for o in bpy.context.selected_objects if o.type == "MESH"]
    # Convert Rodin Shaded GLB material to zero-emission Principled PBR so static scans
    # are evaluated under the exact same 2D-matched studio lighting as all animated rigs.
    convert_scene_to_pbr()
    corners = np.array([list(p) for p in mesh.bound_box])
    low, high = corners[:, 2].min(), corners[:, 2].max()
    scale = 0.35 / (high - low)
    mesh.matrix_world = Matrix.Translation((0, 0, 1.55 - scale * low)) @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    return mesh, path


def capture_scans(out, optix):
    folder = out / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    sources = {}
    actor = out.parent.name
    for cue, name in SCANS.items():
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        data = bpy.data.cameras.new("Camera")
        scene.camera = bpy.data.objects.new("Camera", data)
        scene.collection.objects.link(scene.camera)
        studio(scene, optix, actor=actor)
        _, path = import_scan(name)
        sources[name] = sha(path)
        for view in VIEWS:
            orbit(scene.camera, *view)
            scene.render.filepath = str(folder / (stem(cue, view) + ".png"))
            bpy.ops.render.render(write_still=True)
    dump(
        folder / "index.json",
        dict(
            blender=bpy.app.version_string,
            sources=sources,
            inputs=render_dependencies(actor, "rodin"),
            optix=optix,
            views=VIEWS,
            pbr=True,
            **light_settings(actor),
        ),
    )
