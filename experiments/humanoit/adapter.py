"""Read-only Blender adapter for the pinned Humanoit game GLB (no custom rig edits)."""

import bpy
import numpy as np

from _internal.bench import protocol as oc
from _internal.bench.anatomy import Anatomy, topology
from _internal.bench.rig import Rig, xyz

EYE = "e6376b3a1092178f55948f59491d8ace6e6803540f6d3e5e6a25839b904eb313"
TOPOLOGY = {
    "Fitted body": "c6b97405a49970880b494a8761a5f4e7be92caa401897828ed61d2231b5ba8c8",
    "Right eye": EYE,
    "Left eye": EYE,
    "Individual brow hairs": "d7775732afbe8712fd2beb9171c06da1b18d0cdbfd770e2d873fc7c77a1a936a",
    "Articulated lashes": "f9d07e8fba6276d12196c217aadf96614ddf67218c94bd8ba173fcf67211a14c",
    "Teeth": "adce29bacb0234d2397baaa33cd798660bc56502a06a600ecb313e5a52cba539",
}


class GameAnatomy(Anatomy):
    def __init__(self, rig, objects):
        self.rig = rig
        self.skin = 0
        teeth = objects["Teeth"]
        self.oral_objects = {teeth}
        self.dental_slots = set()
        # src/head/dentition.js: upper arch, lower crowns, lower gingiva.
        # src/portrait/dentition.js appends oralCavity; its linear red is
        # .044 + .226 * wet. Exclude the throat at the tissue midpoint.
        mesh = teeth.data
        ids = np.empty(len(mesh.loops), np.int32)
        mesh.loops.foreach_get("vertex_index", ids)
        colors = np.empty((len(ids), 4), np.float32)
        mesh.color_attributes["Color"].data.foreach_get("color", colors.ravel())
        tongue = np.unique(ids[(ids >= 82756) & (colors[:, 0] > 0.157)])
        if len(tongue) != 446:
            raise ValueError("Unknown tongue annotation: verify the neutral oral tissue colors")
        self.parts = {
            "left_eye": [(objects["Left eye"], slice(None))],
            "right_eye": [(objects["Right eye"], slice(None))],
            "lower_teeth": [(teeth, slice(41898, 66662))],
            "tongue": [(teeth, tongue)],
        }


class GameRig(Rig):
    """Apply the same named weight to every primitive, as in the GLB player."""

    def __init__(self, actor, method):
        self.actor, self.method, self.manual = actor, method, False
        self.path = oc.humanoit_asset(actor, method)
        self.origin = oc.read(self.path.with_suffix(".json"))
        oc.check_humanoit(actor, method, self.origin, oc.sha(self.path))
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(self.path), merge_vertices=False)
        self.scene = scene = bpy.context.scene
        scene.camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        scene.collection.objects.link(scene.camera)
        parts = {o.name: o for o in scene.objects if o.type == "MESH" and o.data.shape_keys}
        if {n: topology(o.data) for n, o in parts.items()} != TOPOLOGY:
            raise ValueError("Unexpected Humanoit topology: recheck the registered anatomy")
        self.names, self.values, self.cues, self.peaks = oc.targets()
        self.head = parts["Fitted body"]
        self.keys = self.head.data.shape_keys
        self.channels = [n for n in self.names if n in self.keys.key_blocks]
        if set(self.names) - set(self.channels) != {"mouthClose"}:
            raise ValueError("Unexpected game controls")
        self.bindings = []
        root = self.head.parent
        self.hair = scene.objects.get("Baked hair cards")
        if (self.hair is None or self.hair.parent != root
                or len(self.hair.data.vertices) != self.origin["groom"]["vertices"]):
            raise ValueError("Missing or detached Humanoit hair cards")
        # The default eight transparent layers leave black rectangles in dense locks.
        scene.cycles.transparent_max_bounces = 80
        for obj in parts.values():
            blocks = obj.data.shape_keys.key_blocks
            if obj.parent != root or set(blocks.keys()) != {"Basis", *self.channels}:
                raise ValueError(f"Missing primitive or channels on {obj.name}")
            self.bindings.append([(i, blocks[n]) for i, n in enumerate(self.names) if n in blocks])
        # Rigid translation only. Match the capture volume without scaling the face
        # or moving either eye relative to the lids. Keep the native rest armature.
        root.data.pose_position = "REST"
        eyes = [parts[name] for name in ("Left eye", "Right eye")]
        center = np.mean([xyz(o.data.vertices, o.matrix_world).mean(0) for o in eyes], axis=0)
        root.location.x -= float(center[0]) / 1000
        root.location.z += 1.765 - float(center[2]) / 1000
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.anatomy = GameAnatomy(self, parts)
        self.set(self.peaks[0])

    def set(self, values):
        for bindings in self.bindings:
            for i, block in bindings:
                block.value = float(values[i])
        self.dg.update()
