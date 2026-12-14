"""Measure actual evaluated vertices at rest, without rendering or saving assets."""

import json
from itertools import combinations

import bpy
import numpy as np

from .protocol import FACE_CSV, FPS, ISO_CSV, controls, dump, save_csv, sha
from .rig import mm, xyz

PROBES = ("mouthSmileLeft", "mouthSmileRight", "eyeBlinkLeft", "eyeBlinkRight", "jawOpen", "browInnerUp")
RATE = 192
RELIEF = "Corrective | continuous Agentic laugh relief"


def sensors(rig):
    world = rig.head.matrix_world.copy()
    keys = rig.keys.key_blocks
    base = xyz(keys[0].data, world)
    patches, info = [], []
    for name in PROBES:
        displacement = np.linalg.norm(xyz(keys[name].data, world) - base, axis=1)
        i = int(displacement.argmax())
        if displacement[i] < 0.01:
            raise ValueError(f"No usable probe for {name}")
        patch = np.flatnonzero(np.linalg.norm(base - base[i], axis=1) <= 4.0).tolist()
        patches.append(patch)
        info.append(dict(name=name, vertex=i, center_mm=base[i].tolist(), count=len(patch)))

    def sample(values):
        rig.set(values)
        vertices = rig.head_points()
        if len(vertices) != len(base):
            raise ValueError("Topology changed during deformation")
        return np.array([mm([vertices[j].co[:] for j in patch], world).mean(axis=0) for patch in patches])

    return sample, info


def isolated(rig, out):
    names, vals, labels = controls(ISO_CSV)
    if names != rig.names:
        raise ValueError("Mismatched channels in isolated clip")
    # A hidden tongue with a closed jaw is not equivalent to a missing target.
    tongue = rig.scene.objects.get("Tongue | dorsum and tip")
    neutral = rig.peaks[0]
    result = []
    for name in names:
        ids = np.flatnonzero(np.array(labels) == name)
        peak = int(ids[vals[ids, names.index(name)].argmax()])
        obj = tongue if name == "tongueOut" and tongue else rig.head
        rig.set(neutral)
        base = xyz(obj.evaluated_get(rig.dg).data.vertices, obj.matrix_world)
        rig.set(vals[peak])
        moved = xyz(obj.evaluated_get(rig.dg).data.vertices, obj.matrix_world)
        d = np.linalg.norm(moved - base, axis=1)
        contextual = None
        if name == "tongueOut":
            opened = rig.peaks[9].copy()
            opened[names.index(name)] = 0.0
            rig.set(opened)
            rest = xyz(obj.evaluated_get(rig.dg).data.vertices, obj.matrix_world)
            rig.set(rig.peaks[9])
            extended = xyz(obj.evaluated_get(rig.dg).data.vertices, obj.matrix_world)
            contextual = np.linalg.norm(extended - rest, axis=1).max()
        result.append(
            dict(
                channel=name,
                frame=peak,
                named=int(name in rig.channels),
                mesh=obj.name,
                peak_mm=d.max(),
                rms_mm=np.sqrt((d * d).mean()),
                responds=int(name in rig.channels and d.max() >= 0.05),
                open_jaw_tongue_mm=contextual,
            )
        )
    save_csv(out / "channels.csv", result)


def stress(rig, sample, out, rates):
    # Fixed stress input around the observed smile threshold. This test never
    # changes the published rig or contributes ablated frames to image scores.
    blocks = rig.keys.key_blocks
    key = blocks.get(RELIEF)
    peak = rig.peaks[2]
    results = []
    for muted in [False, True] if key else [False]:
        if key:
            key.mute = muted
            rig.keys.update_tag()
        before, after = (sample(peak * (2 / 3 + x)) for x in (-1e-5, 1e-5))
        jump = np.linalg.norm(before - after, axis=1)
        points = np.array([sample(peak * (1 - t)) for t in rates])
        for fps in (24, 48, 96, 192):
            step = np.linalg.norm(np.diff(points[:: RATE // fps], axis=0), axis=2)
            results.append(
                dict(
                    relief_muted=int(muted),
                    fps=fps,
                    left_max_step_mm=step[:, 0].max(),
                    right_max_step_mm=step[:, 1].max(),
                    left_epsilon_jump_mm=jump[0],
                    right_epsilon_jump_mm=jump[1],
                )
            )
    if key:
        key.mute = False
        rig.keys.update_tag()
    save_csv(out / "laugh-release.csv", results)


def measure(rig, out):
    out.mkdir(parents=True, exist_ok=True)
    sample, info = sensors(rig)
    print("Probes:", [(p["name"], p["count"]) for p in info], flush=True)
    isolated(rig, out)
    t = np.linspace(0.0, 1.0, RATE + 1)
    easing = t**3 * (10 + t * (-15 + 6 * t))
    stress(rig, sample, out, easing)
    # Static blendshape rigs: the reverse transition traverses the same samples.
    # Test each unordered pair once, from higher to lower cue number.
    pairs = list(combinations(range(11), 2))
    traces = []
    for i, (a, b) in enumerate(pairs):
        points = [sample((1 - u) * rig.peaks[b] + u * rig.peaks[a]) for u in easing]
        traces.append(points)
        if (i + 1) % 5 == 0:
            print(f"{i + 1}/{len(pairs)} pairs", flush=True)
    clip = np.array([sample(v) for v in rig.values])
    np.savez_compressed(
        out / "geometry.npz",
        pairs=pairs,
        traces=traces,
        clip=clip,
        rate=RATE,
        probes=PROBES,
        supported=[n in rig.channels for n in rig.names],
    )
    dump(
        out / "geometry.json",
        dict(
            blender=bpy.app.version_string,
            rig=sha(rig.path),
            controls=sha(FACE_CSV),
            isolated=sha(ISO_CSV),
            fps=FPS,
            rate=RATE,
            radius_mm=4.0,
            dental_registration=json.loads(rig.head.get("dental_registration", "null")),
            probes=info,
        ),
    )
