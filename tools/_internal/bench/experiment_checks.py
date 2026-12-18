"""Head diagnostics shared by the external rig adapters and the benchmark."""

from . import protocol as oc


def render(rig, out, optix):
    import bpy
    from . import readiness_blender as check

    actor = rig.actor
    folder = out / "readiness"
    folder.mkdir(exist_ok=True)
    x, hi, lo = oc.read(out / "aperture.json")["box_m"]
    closure = check.measure_closure(rig)
    uv = check.measure_uv(rig)
    oral = check.mouth(rig, x, hi, lo)
    oral["mouth_stretch_p99"] = check.measure_mouth_stretch(rig)
    parts = check.measure_parts(rig)
    check.render_panels(rig, (x, (hi + lo) / 2), folder, actor=actor, optix=optix)
    data = dict(
        actor=actor,
        method=rig.method,
        asset=oc.sha(rig.path),
        engine=bpy.app.version_string,
        optix=optix,
        **closure,
        **uv,
        **oral,
        **parts,
    )
    oc.dump(folder / "geometry_readiness.json", data)


def evidence(out, pics):
    import cv2
    import numpy as np
    from . import diagnostics
    from .references import load_image, write_image

    folder = out / "readiness"
    front, box = diagnostics.locate_aperture(out)
    if box != oc.read(out / "aperture.json"):
        raise ValueError("Laugh measurement and panel use different rays")
    head = oc.read(folder / "geometry_readiness.json")
    if head["asset"] != oc.read(out / "frames/index.json")["asset"]:
        raise ValueError("Different rigs in render and head checks")
    # Use the original, unscaled diagnostic pixels, with a label above each.
    panels = []
    for filename, label in diagnostics.PANELS:
        panel = load_image(folder / filename)
        panel = cv2.copyMakeBorder(
            panel, diagnostics.HEADER, 0, 0, 0, cv2.BORDER_CONSTANT, value=(24, 24, 24)
        )
        cv2.putText(panel, label, (8, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (238, 240, 236), 1, cv2.LINE_AA)
        panels.append(panel)
    strip = pics / "readiness.png"
    write_image(strip, np.hstack(panels))
    mask = pics / "face-mask.png"
    write_image(mask, np.load(folder / "face_mask.npy", allow_pickle=False))
    probe = pics / "mouth-probe.png"
    write_image(probe, diagnostics.probe_panel(front, load_image(folder / "04_mouth.png"), box["box_m"]))
    return dict(aperture=box, geometry=head, strip=oc.sha(strip), mask=oc.sha(mask), probe=oc.sha(probe))
