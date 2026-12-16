"""Neutral MH.6 template shared by the two correspondence experiments (Blender)."""

from hashlib import sha256

import numpy as np

from .anatomy import topology
from .protocol import ROOT, read
from .rig import Rig, xyz


def signature(rig):
    # Blender file bytes include save-session metadata. Fingerprint the actual
    # template in micrometres, with the registered topology and channel order.
    mesh = rig.head
    rest = xyz(rig.keys.key_blocks[0].data, mesh.matrix_world)
    digest = sha256(bytes.fromhex(topology(mesh.data)))
    digest.update(np.rint(rest * 1000).astype("<i4"))
    digest.update(",".join(rig.channels).encode())
    return digest.hexdigest()


def load_guide():
    rig = Rig("metahuman", "heartwing")
    if signature(rig) != read(ROOT / "benchmark/calibration.json")["guide"]:
        raise ValueError("Local template differs from the neutral used for calibration")
    return rig


def linear_targets(rig):
    """Evaluate one-hot controls in world mm, including secondary drivers."""
    zero = np.zeros(len(rig.names))
    try:
        for name, pose in zip(rig.names, np.eye(len(zero)), strict=True):
            rig.set(pose)
            yield name, xyz(rig.head_points(), rig.head.matrix_world)
    finally:
        rig.set(zero)


def render_guide(out, optix):
    import bpy
    from . import capture
    from .protocol import dump

    rig = Rig("metahuman", "heartwing")
    capture.studio(rig.scene, optix, actor="heartwing")
    capture.orbit(rig.scene.camera, 0, 0)
    rig.set(np.zeros(len(rig.names)))
    rig.scene.render.filepath = str(out / "metahuman.png")
    bpy.ops.render.render(write_still=True)
    dump(out / "guide.json", {"guide": signature(rig)})
