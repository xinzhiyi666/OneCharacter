"""Render the same normalized one-second laugh release and its threshold pair."""

import bpy
import numpy as np

from .capture import orbit, studio
from .protocol import FPS, save_csv


def release(rig, out, optix):
    folder = out / "release"
    folder.mkdir(exist_ok=True)
    studio(rig.scene, optix, actor=out.parent.name)
    orbit(rig.scene.camera, 0, 0)
    t = np.linspace(0.0, 1.0, FPS + 1)
    amounts = 1 - t**3 * (10 + t * (-15 + 6 * t))
    samples = [(f"{i:02d}", amount) for i, amount in enumerate(amounts)]
    samples += [("before", 2 / 3 + 1e-5), ("after", 2 / 3 - 1e-5)]
    for label, amount in samples:
        rig.set(amount * rig.peaks[2])
        rig.scene.render.filepath = str(folder / (label + ".png"))
        bpy.ops.render.render(write_still=True)
    save_csv(folder / "controls.csv", (dict(label=label, amount=v) for label, v in samples))
