"""Launch headless captures and refresh one track's diagnostic evidence."""

import subprocess
from pathlib import Path

from .protocol import HUMANOIT, dump


def run_blender(out, steps, blender, optix):
    cmd = [
        blender,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "-t",
        "6",
        "--python-exit-code",
        "1",
        "-P",
        str(Path(__file__).with_name("blender_task.py")),
        "--",
        str(out),
        *steps,
    ]
    if optix:
        cmd.append("--optix")
    subprocess.run(cmd, check=True)


def check_track(out, blender, optix):
    from . import diagnostics

    actor, method = out.parent.name, out.name
    if method not in HUMANOIT[actor]:
        diagnostics.run_track(out, blender, optix)
        return

    from . import experiment_checks

    folder = out / "readiness"
    marker = folder / "readiness.json"
    marker.unlink(missing_ok=True)
    inputs = diagnostics.inputs(actor, method)
    _, aperture = diagnostics.locate_aperture(out)
    dump(out / "aperture.json", aperture)
    run_blender(out, ["readiness"], blender, optix)
    evidence = experiment_checks.evidence(out, folder)
    if inputs != diagnostics.inputs(actor, method):
        raise ValueError(f"Diagnostic inputs changed during render: {out}")
    dump(marker, dict(inputs=inputs, **evidence))
