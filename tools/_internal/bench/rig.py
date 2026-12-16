"""Load a benchmark subject in a disposable Blender process. Never save it."""

from functools import cached_property
from pathlib import Path

import bpy
import numpy as np

from ..characters import FULL_BODY
from .protocol import PROJECTED_FILES, source_paths, targets


class Rig:
    def __init__(self, method, actor="heartwing", experiment_root=None, *, source=None):
        self.method = method
        self.actor = actor
        if source is not None:
            self.path = Path(source)
        elif method == "metahuman":
            self.path = FULL_BODY[actor]
        elif method in PROJECTED_FILES:
            self.path = Path(experiment_root) / actor / PROJECTED_FILES[method]
        else:
            (self.path,) = source_paths(actor, method)
        if not self.path.is_file():
            raise FileNotFoundError(f"Missing {self.path}. Build the local character before using its rig.")
        bpy.ops.wm.open_mainfile(filepath=str(self.path), use_scripts=False)
        self.scene = scene = bpy.context.scene
        scene.frame_set(1)
        self.names, self.values, self.cues, self.peaks = targets()
        self.manual = method == "manual"
        (self.head,) = [
            o
            for o in scene.objects
            if o.type == "MESH"
            and o.data.shape_keys
            and (not self.manual or len(o.data.vertices) == 405975)
            and all(n in o.data.shape_keys.key_blocks for n in ("jawOpen", "eyeBlinkLeft", "mouthSmileLeft"))
        ]
        self.keys = self.head.data.shape_keys
        self.ctrl = self.keys.key_blocks
        if self.manual:
            (self.ctrl,) = [o for o in scene.objects if all(n in o for n in self.names)]
            self.ctrl.animation_data_clear()
        for obj in scene.objects:
            if obj.type == "ARMATURE":
                obj.animation_data_clear()
                obj.data.pose_position = "REST"
        self.channels = [n for n in self.names if n in self.ctrl]
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.set(self.peaks[0])

    @cached_property
    def anatomy(self):
        from .anatomy import Anatomy

        return Anatomy(self)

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
