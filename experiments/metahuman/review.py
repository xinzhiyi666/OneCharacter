"""Fixed-view, full-length review videos from the same rigs and CSVs as the tests."""

from contextlib import contextmanager
import csv
import subprocess

from common import LOCAL, ROOT
import cv2
import numpy as np

from _internal.bench.protocol import FACE_CSV, ISO_CSV, BODY_CSV, FPS, read, rows, sha, stem
from _internal.bench.references import load_image
from _internal.bench.sheets import write_preview


def caption(frame, left, right):
    tile = cv2.copyMakeBorder(frame, 0, 42, 0, 0, cv2.BORDER_CONSTANT, value=(33, 31, 30))
    font = cv2.FONT_HERSHEY_SIMPLEX
    width = cv2.getTextSize(right, font, 0.45, 1)[0][0]
    cv2.putText(tile, left, (13, len(frame) + 26), font, 0.49, (229, 234, 233), 1, cv2.LINE_AA)
    cv2.putText(
        tile,
        right,
        (frame.shape[1] - width - 12, len(frame) + 26),
        font,
        0.45,
        (190, 203, 203),
        1,
        cv2.LINE_AA,
    )
    return tile


@contextmanager
def encode(ffmpeg, path, w, h):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".part.mp4")
    cmd = [
        ffmpeg,
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgr24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-threads",
        "4",
        "-c:v",
        "libx264",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        yield proc.stdin
        proc.stdin.close()
    if proc.returncode:
        raise RuntimeError(f"Encoder failed for {path}")
    tmp.replace(path)


def clip_specs(with_body):
    specs = {
        "expressions": (1024, 554, len(rows(FACE_CSV))),
        "release": (512, 554, 4 * (FPS + 1)),
        "isolated-52": (448, 490, len(rows(ISO_CSV))),
    }
    if with_body:
        specs["accurig-mixamo"] = (512, 554, len(rows(BODY_CSV)))
    return specs


def clip_hashes(dest, actors, with_body):
    specs = clip_specs(with_body)
    folder = dest / "Media/videos"
    paths = [folder / f"{actor}-{name}.mp4" for actor in actors for name in specs]
    return {path.name: sha(path) for path in paths}


def sync_outputs(dest, actors, *, verify=False):
    """The default deliverables must be the exact files reviewed in the canonical report."""
    from shutil import copyfile

    clips = {
        "expressions": ("face", "expressions", "288 frames; front and 32 degrees"),
        "isolated-52": ("face", "isolated-52", "1300 frames; 52 isolated controls"),
        "accurig-mixamo": ("body", "27-accurig-mixamo", "2046 frames; 27 retargeted actions"),
    }
    manifest = ROOT / "inventory.csv"
    inventory = rows(manifest)
    previews = []
    for actor in actors:
        for name, (folder, label, description) in clips.items():
            source = dest / "Media/videos" / f"{actor}-{name}.mp4"
            target = ROOT / "outputs" / folder / f"{actor}-metahuman-{label}.mp4"
            digest = sha(source)
            if not verify:
                target.parent.mkdir(parents=True, exist_ok=True)
                copyfile(source, target)
            if not target.is_file() or sha(target) != digest:
                raise ValueError(f"Character preview differs from measured video: {target}")
            previews.append(dict(
                paper_path=target.relative_to(ROOT).as_posix(),
                source=source.relative_to(ROOT).as_posix(),
                status=f"MetaHuman MH.6; {description} at 24 fps",
                sha256=digest,
            ))
    paths = {r["paper_path"] for r in previews}
    if verify:
        if [r for r in inventory if r["paper_path"] in paths] != previews:
            raise ValueError("Stale preview records in inventory.csv")
        return
    retained = [r for r in inventory if r["paper_path"] not in paths]
    with manifest.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(inventory[0]), quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writeheader()
        writer.writerows(retained + previews)


def verify_clips(dest, actor, with_body):
    """Decode every frame; compare the front view to lossless control samples."""
    from _internal.bench.camera import project
    from _internal.bench.photometry import lookup
    from _internal.bench.protocol import targets

    folder = dest / "results" / actor / "metahuman"
    images = dest / "Media/images" / actor / "metahuman"
    calibration = read(folder / "calibration.json")
    matrix = np.asarray(calibration["matrix"])
    lut = lookup(calibration["color"])
    peaks = {i * FPS - 1: cue[:2] for i, cue in enumerate(targets()[2], 1) if i != 10}
    specs = clip_specs(with_body)
    for name, (width, height, count) in specs.items():
        path = dest / "Media/videos" / f"{actor}-{name}.mp4"
        cap = cv2.VideoCapture(str(path))
        try:
            if not cap.isOpened() or abs(cap.get(cv2.CAP_PROP_FPS) - FPS) > 0.001:
                raise ValueError(f"Cannot play at {FPS} fps: {path}")
            for i in range(count):
                ok, frame = cap.read()
                if not ok or frame.shape != (height, width, 3) or np.ptp(frame[: height - 42 : 6, ::6]) < 16:
                    raise ValueError(f"Missing, blank or malformed frame: {path} at {i}")
                if name == "expressions" and i in peaks:
                    ref = load_image(images / "response" / (peaks[i] + ".png"))
                    view = project(frame[:512, :512], matrix, lut)
                    if cv2.PSNR(view, ref) < 34:
                        raise ValueError(f"Video / measured pose mismatch: {path} at {i}")
            if cap.read()[0]:
                raise ValueError(f"Extra frames: {path}")
        finally:
            cap.release()
    print(actor, "verified", sum(spec[2] for spec in specs.values()), "decoded frames")


def eye_sheet(out, dest):
    actor = out.parent.name
    folder = out / "eyes"
    rows = []
    for row in read(folder / "index.json"):
        panels = []
        for p in row:
            image = load_image(folder / p["file"])
            title = f"{actor.title()}   /   Blink {p['blink']}%"
            panels.append(caption(image, title, f"{p['yaw']} deg     Frame {p['frame']}"))
        rows.append(np.hstack(panels))
    path = dest / f"Media/images/{actor}-eyes.webp"
    path.parent.mkdir(exist_ok=True, parents=True)
    write_preview(path, np.vstack(rows))


def videos(out, dest, ffmpeg, face_only):
    videos = dest / "Media/videos"
    actor = out.parent.name
    full = read(out / "frames/index.json")
    quarter = read(out / "quarter/index.json")
    isolated = read(out / "isolated/index.json")
    if not (
        quarter["controls"] == full["controls"] == sha(FACE_CSV) and isolated["controls"] == sha(ISO_CSV)
    ):
        raise ValueError("Control files changed during review")
    eye_sheet(out, dest)
    with encode(ffmpeg, videos / f"{actor}-expressions.mp4", 1024, 554) as stream:
        for i, row in enumerate(rows(FACE_CSV)):
            front = load_image(out / "frames" / (stem(full["first"][i], (0, 0)) + ".png"))
            angle = load_image(out / "quarter" / f"{quarter['first'][i]:04d}.png")
            frame = np.hstack([front, angle])
            label = f"{actor.title()}   /   {row['cue']}"
            stream.write(caption(frame, label, f"MetaHuman     0 / 32 deg     {i:03d}").tobytes())
    with encode(ffmpeg, videos / f"{actor}-release.mp4", 512, 554) as stream:
        for i in range(FPS + 1):
            image = load_image(out / "release" / f"{i:02d}.png")
            label = caption(image, "Laugh to neutral", f"1/4 speed    {i:02d} / 24")
            stream.write(label.tobytes() * 4)
    with encode(ffmpeg, videos / f"{actor}-isolated-52.mp4", 448, 490) as stream:
        for i, row in enumerate(rows(ISO_CSV)):
            image = load_image(out / "isolated" / f"{isolated['first'][i]:04d}.png")
            value = float(row[row["cue"]])
            stream.write(caption(image, row["cue"], f"{value:.2f}    {i:04d}").tobytes())
    if not face_only:
        with encode(ffmpeg, videos / f"{actor}-accurig-mixamo.mp4", 512, 554) as stream:
            for i, row in enumerate(rows(BODY_CSV)):
                image = load_image(out / "body" / f"{i:04d}.png")
                label = row["action"].split("|")[-1].strip().replace("_", " ")
                stream.write(caption(image, label, f"{actor.title()}    {i:04d}").tobytes())
    print("Local expression timeline:", LOCAL / "outputs" / actor / f"{actor}-expressions.blend")
