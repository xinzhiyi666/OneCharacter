"""Load a benchmark subject in a disposable Blender process. Never save it."""

import bpy
import numpy as np

from .protocol import source_paths, targets


class Rig:
    def __init__(self, method, actor="heartwing"):
        (self.path,) = source_paths(actor, method)
        bpy.ops.wm.open_mainfile(filepath=str(self.path), use_scripts=False)
        self.scene = scene = bpy.context.scene
        scene.frame_set(1)
        self.names, self.values, self.cues, self.peaks = targets()
        self.manual = method == "manual"
        prefix = "Head - original Rodin"
        self.head = next(o for o in scene.objects if o.name.startswith(prefix))
        self.keys = self.head.data.shape_keys
        self.ctrl = scene.objects["ARKit | 52 coefficients"] if self.manual else self.keys.key_blocks
        if self.manual:
            self.ctrl.animation_data_clear()
        for obj in scene.objects:
            if obj.type == "ARMATURE":
                obj.animation_data_clear()
                obj.data.pose_position = "REST"
        self.channels = [n for n in self.names if n in self.ctrl]
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.set(self.peaks[0])

    def set(self, values):
        if self.manual:
            for name, v in zip(self.names, values, strict=True):
                self.ctrl[name] = float(v)
            self.ctrl.update_tag()
        else:
            for name, v in zip(self.names, values, strict=True):
                if name in self.ctrl:
                    self.ctrl[name].value = float(v)
            self.keys.update_tag()
        self.dg.update()

    def head_points(self):
        return self.head.evaluated_get(self.dg).data.vertices


def xyz(vertices, world):
    coords = np.empty(3 * len(vertices), dtype=np.float32)
    vertices.foreach_get("co", coords)
    return mm(coords.reshape(-1, 3), world)


def mm(coords, world):
    matrix = np.asarray(world)
    return (np.asarray(coords) @ matrix[:3, :3].T + matrix[:3, 3]) * 1000
