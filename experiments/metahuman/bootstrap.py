"""Local prerequisites for UE 5.6 + the Epic OpenRigLogic CPython bindings."""

import argparse
import importlib
import json
import os
from pathlib import Path
from shutil import copy2, copytree
import subprocess
import sys
from tempfile import TemporaryDirectory

from common import DNA, LOCAL, MAPPING, ORIGIN, RECIPE, WORK, provenance
from _internal.bench.protocol import sha

HERE = Path(__file__).resolve().parent


def compile_sdk():
    src = LOCAL / "OpenRigLogic"
    root = LOCAL / "deps/swig/data"
    swig = root / "share/swig/4.4.0"
    env = {**os.environ, "SWIG_LIB": str(swig)}
    config = [
        "cmake",
        "-S",
        ".",
        "-B",
        "build",
        "-G",
        "Visual Studio 17 2022",
        "-A",
        "x64",
        "-DRL_BUILD_TESTS=OFF",
        "-DRL_BUILD_BENCHMARKS=OFF",
        "-DRL_BUILD_EXAMPLES=OFF",
        "-DRL_BUILD_PYTHON_WRAPPER=3.12",
        "-DDNA_BUILD_PYTHON_WRAPPER=3.12",
        f"-DPython3_ROOT_DIR={Path(sys.base_prefix).as_posix()}",
        f"-DSWIG_EXECUTABLE={root.as_posix()}/bin/swig.exe",
        f"-DSWIG_DIR={swig.as_posix()}",
        f"-DCMAKE_INSTALL_PREFIX={LOCAL.as_posix()}/sdk",
    ]
    subprocess.run(config, check=True, cwd=src, env=env)
    subprocess.run(
        ["cmake", "--build", "build", "--config", "Release", "--parallel", "6", "--target", "install"],
        check=True,
        cwd=src,
        env=env,
    )
    # common added sdk/lib to sys.path before it existed on a fresh checkout.
    importlib.invalidate_caches()


def export_character(ue, compiler=None):
    engine = ue / "Engine"
    version = json.loads((engine / "Build/Build.version").read_text(encoding="utf-8-sig"))
    if (version["MajorVersion"], version["MinorVersion"]) != (5, 6):
        raise ValueError("This experiment targets the 5.6 Creator identity API and gizmo layout")
    template = engine / "Plugins/MetaHuman/MetaHumanCharacter/Content/Face/IdentityTemplate/SKM_Face.dna"
    if not template.is_file():
        raise FileNotFoundError(f"Install MetaHuman Character for UE 5.6: {template}")
    project = WORK / "RigProbe/RigProbe.uproject"
    (project.parent / "Content").mkdir(parents=True, exist_ok=True)
    copy2(HERE / project.name, project)
    copytree(HERE / "Source", project.parent / "Source", dirs_exist_ok=True)
    # Link with Epic's installed import library. Compile only our editor module;
    # load the existing Creator plugins at runtime, without rebuilding UE.
    build = [
        str(engine / "Build/BatchFiles/Build.bat"),
        "RigProbeEditor", "Win64", "Development", f"-Project={project}",
        "-DisablePlugin=MetaHumanCharacter+MetaHumanCoreTech",
        "-NoHotReloadFromIDE", "-NoEngineChanges", "-MaxParallelActions=4",
    ]
    if compiler:
        build.append(f"-CompilerVersion={compiler}")
    subprocess.run(build, check=True, cwd=engine)
    exe = engine / "Binaries/Win64/UnrealEditor-Cmd.exe"
    cmd = [
        str(exe),
        str(project),
        "-EnablePlugins=MetaHumanCharacter,MetaHumanCoreTech",
        "-run=pythonscript",
        f"-script={HERE / 'ue_mapping.py'}",
        "-unattended",
        "-nullrhi",
        "-nosplash",
        "-nosound",
        "-nop4",
        "-NoAssetRegistryCache",
        "-NoLiveCoding",
        "-NoShaderCompile",
        "-stdout",
        "-NoAnalytics",
        "-NoCrashDialog",
        "-NoAutoLoadPlugins",
        "-DDC-ForceMemoryCache",
        "-ddc=InstalledNoZenLocalFallback",
    ]
    LOCAL.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=LOCAL) as temp:
        generated = Path(temp) / DNA.name
        mapping = Path(temp) / MAPPING.name
        subprocess.run([*cmd, f"-OCExportDNA={generated}"], check=True,
                       env={**os.environ, "OC_ARKIT_MAPPING": str(mapping)})
        record = check(generated, mapping)
        from epic import read_dna, xyz
        import numpy as np

        neutral = xyz((read_dna(generated), "getVertexPosition"), 0)
        original = xyz((read_dna(template), "getVertexPosition"), 0)
        delta = float(np.linalg.norm(neutral - original, axis=1).max() * 10)
        if delta < 1:
            raise ValueError("The exported face is too close to the unedited template")
        record.update(
            engine=f"5.6.{version['PatchVersion']}", changelist=version["Changelist"],
            source="FMetaHumanCharacterIdentity::FState::StateToDna",
            template_sha256=sha(template), max_edit_mm=round(delta, 4),
        )
        generated.replace(DNA)
        mapping.replace(MAPPING)
    ORIGIN.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Local UE character:", DNA, record)


def check(path=DNA, mapping=MAPPING):
    from epic import EpicRig
    import numpy as np

    rig = EpicRig(path, mapping)
    rest = rig.evaluate(np.zeros(52))
    if not np.allclose(rest, rig.rest, atol=0.002):
        raise ValueError("Rest pose does not reproduce the DNA mesh")
    for name, control in zip(rig.names, np.eye(52), strict=True):
        if name != "mouthClose" and np.max(np.abs(rig.evaluate(control) - rest)) < 0.001:
            raise ValueError(f"Inactive control: {name}")
    base = np.zeros(52)
    base[rig.names.index("jawOpen")] = 0.6
    opened = rig.evaluate(base)
    base[rig.names.index("mouthClose")] = 1
    closure = np.linalg.norm(rig.evaluate(base) - opened, axis=1).max() * 10
    if closure < 1:
        raise ValueError("The contextual lip-seal control is not responding")
    print("Epic DNA loaded, 52 inputs. Jaw at .6, lip seal maximum displacement (mm):", round(closure, 3))
    return dict(
        database=rig.reader.getDBName(), joints=rig.reader.getJointCount(),
        blend_channels=rig.reader.getBlendShapeChannelCount(), raw_controls=rig.reader.getRawControlCount(),
        recipe_sha256=sha(RECIPE), dna_sha256=sha(path), mapping_sha256=sha(mapping),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--compile", action="store_true")
    cli.add_argument("--ue", type=Path, help="Installed UE_5.6 directory; omitted to check the existing local export")
    cli.add_argument("--compiler", help="Optional MSVC toolset version for UnrealBuildTool")
    args = cli.parse_args()
    if sys.version_info[:2] != (3, 12):
        cli.error("Use CPython 3.12 for the pinned binary bindings")
    if args.compile:
        compile_sdk()
    if args.ue:
        export_character(args.ue.resolve(), args.compiler)
    else:
        provenance()
        check()
