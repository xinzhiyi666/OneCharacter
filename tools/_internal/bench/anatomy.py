"""Versioned topology annotations. Object and material labels are not evidence."""

import hashlib

import numpy as np

from .protocol import INPUTS, read
from .rig import xyz

REGIONS = INPUTS / "controls/face/anatomy.json"


def topology(mesh):
    digest = hashlib.sha256()
    for elements, name in (
        (mesh.loops, "vertex_index"),
        (mesh.polygons, "loop_total"),
        (mesh.polygons, "material_index"),
    ):
        values = np.empty(len(elements), dtype="<i4")
        elements.foreach_get(name, values)
        digest.update(values)
    return digest.hexdigest()


class Anatomy:
    """Bind neutral annotations once; never select vertices from a driven pose."""

    def __init__(self, rig):
        regions = read(REGIONS)
        if regions["version"] != 1:
            raise ValueError("Unknown anatomy schema")
        self.rig = rig
        self.parts = {name: [] for name in ("left_eye", "right_eye", "lower_teeth", "tongue")}
        self.oral_objects = set()
        self.dental_slots = set()
        head = rig.head
        key = "metahuman" if rig.method == "tps" else rig.method
        spec = regions[key]
        self.skin = spec["skin_slot"]
        if not 0 <= self.skin < len(head.data.materials):
            raise ValueError("Missing annotated skin material")
        if key == "proxy":
            return  # Single sheet: no independent eye, tongue or dental components.
        # Both TPS experiments deform the same neutral Heartwing template.
        actor = "heartwing" if rig.method == "tps" else rig.actor
        expected = spec["topology"][actor] if key == "metahuman" else spec["topology"]
        if topology(head.data) != expected:
            raise ValueError(f"Unregistered {key} topology: annotate the changed mesh first")
        if key == "metahuman":
            # Read the registered MH.6 regions directly from the packed neutral
            # instead of requiring the private UE export during playback.
            mesh = head.data
            tri = np.empty((len(mesh.polygons), 3), np.int32)
            mesh.loops.foreach_get("vertex_index", tri.ravel())
            mat = np.empty(len(tri), np.int32)
            mesh.polygons.foreach_get("material_index", mat)
            uv = np.empty((*tri.shape, 2), np.float32)
            mesh.uv_layers["UVMap"].uv.foreach_get("vector", uv.ravel())
            u, v = uv.mean(axis=1).T
            x = xyz(rig.keys.key_blocks[0].data, head.matrix_world)[tri, 0].mean(axis=1)
            masks = {
                "left_eye": (mat == 4) & (x > 0),
                "right_eye": (mat == 4) & (x < 0),
                "lower_teeth": (mat == 1) & (v < 0.8),
                "tongue": (mat == 2) & (u < 0.45),
            }
            if any(not mask.any() for mask in masks.values()):
                raise ValueError("Missing neutral anatomy")
            self.parts = {k: [(head, np.unique(tri[mask]))] for k, mask in masks.items()}
            self.dental_slots = {1, 2, 3}
            return

        # The manual sculpt has fused eyes. Use small annotated iris patches, not lids.
        neutral = xyz(rig.keys.key_blocks[0].data, head.matrix_world)
        for name in ("left_eye", "right_eye"):
            ids = np.flatnonzero(
                np.linalg.norm(neutral - spec[name + "_center_mm"], axis=1) <= spec["iris_radius_mm"]
            )
            if len(ids) < 10:
                raise ValueError(f"Missing iris patch: {name}")
            self.parts[name].append((head, ids))
        # The lower arch, palate and tongue share the same topology; bind by rest coordinates.
        lookup = {h: role for role in ("lower_teeth", "other_oral", "tongue") for h in spec[role]}
        for obj in rig.scene.objects:
            if obj.type != "MESH" or len(obj.data.vertices) != spec["aux_vertices"]:
                continue
            values = np.empty(3 * len(obj.data.vertices), dtype="<f4")
            obj.data.vertices.foreach_get("co", values)
            role = lookup.pop(hashlib.sha256(values).hexdigest(), None)
            if role:
                self.oral_objects.add(obj)
                if role in self.parts:
                    self.parts[role].append((obj, slice(None)))
        if lookup:
            raise ValueError("Missing or changed oral anatomy: check the registered rest meshes")

    def movement(self, name, before, after):
        """P95 displacement on the same visible components in both poses, in head space."""
        if not self.parts[name]:
            return 0.0

        def sample(pose):
            self.rig.set(pose)
            head = self.rig.head.evaluated_get(self.rig.dg)
            # Remove rigid head motion but retain the object's physical scale.
            local = head.matrix_world.inverted()
            scale = np.asarray(head.matrix_world.to_scale())
            parts = {}
            for obj, indices in self.parts[name]:
                evaluated = obj.evaluated_get(self.rig.dg)
                if not evaluated.hide_render:
                    points = xyz(evaluated.data.vertices, local @ evaluated.matrix_world)
                    parts[obj] = points[indices] * scale
            return parts

        a, b = sample(before), sample(after)
        distances = [np.linalg.norm(a[o] - b[o], axis=1) for o in a.keys() & b.keys()]
        return float(np.percentile(np.concatenate(distances), 95)) if distances else 0.0
