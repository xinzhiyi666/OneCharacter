"""Matched-camera review videos. Metrics use the original frames, not this encode."""

import subprocess
from contextlib import ExitStack, contextmanager

import cv2
import numpy as np

from .camera import FRONT, project
from .photometry import lookup
from .protocol import FPS, ROOT, SIZE, controls, read, stem
from .references import load_image

TITLES = {
    "manual": "Manual v02",
    "metahuman": "MetaHuman MH.6",
    "humanoit-2d": "Humanoit 2D",
    "humanoit-3d": "Humanoit 3D",
    "rodin": "Rodin scans",
    "tps": "TPS projection",
    "proxy": "2.5D puppet",
}


def fixed_image(out, index, matrix, lut):
    return project(load_image(out / "frames" / (stem(index, FRONT) + ".png")), matrix, lut)


def plate(image, method, label, *, names=TITLES):
    tile = cv2.copyMakeBorder(image, 0, 48, 0, 0, cv2.BORDER_CONSTANT, value=(33, 31, 30))
    for text, y, size, color in [
        (names[method], SIZE + 20, 0.50, (245, 245, 245)),
        (label, SIZE + 38, 0.38, (195, 205, 200)),
    ]:
        cv2.putText(tile, text, (14, y), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)
    return tile


@contextmanager
def encode(path, ffmpeg, count):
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
        f"{count * SIZE}x{SIZE + 48}",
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
        raise RuntimeError(f"Video encode failed: {tmp}")
    tmp.replace(path)


def comparison(root, methods, media, ffmpeg):
    calibration = {m: read(root / m / "calibration.json") for m in methods}
    matrices = {m: np.asarray(c["matrix"]) for m, c in calibration.items()}
    luts = {m: lookup(c["color"]) for m, c in calibration.items()}
    indices = {m: read(root / m / "frames/index.json")["first"] for m in methods}
    folder = media / "videos"
    _, values, cues = controls()
    with encode(folder / (root.name + "-expressions.mp4"), ffmpeg, len(methods)) as stream:
        for i in range(len(values)):
            tiles = [
                plate(fixed_image(root / m, indices[m][i], matrices[m], luts[m]), m, f"{i:03d}  {cues[i]}")
                for m in methods
            ]
            stream.write(np.hstack(tiles).tobytes())
    with encode(folder / (root.name + "-release.mp4"), ffmpeg, len(methods)) as stream:
        for i in range(FPS + 1):
            tiles = [
                plate(
                    project(load_image(root / m / f"release/{i:02d}.png"), matrices[m], luts[m]),
                    m,
                    f"03 to 01   {i:02d} / 24   |   1/4 speed",
                )
                for m in methods
            ]
            stream.write(np.hstack(tiles).tobytes() * 4)


def _decode(stack, path, count):
    cap = cv2.VideoCapture(str(path))
    stack.callback(cap.release)
    if not cap.isOpened() or cap.get(cv2.CAP_PROP_FPS) != FPS or cap.get(cv2.CAP_PROP_FRAME_COUNT) != count:
        raise ValueError(f"Unexpected clip timing: {path}")
    return cap


def synced_playback(dest, data, *, ffmpeg=None):
    """Join published review clips, never render or score from decoded video.

    With no encoder, replay the same layout against the published comparison.
    """
    from .roster import load_report

    _, _, cues = controls()
    for actor, group in data["comparison"]["actors"].items():
        methods = group["animated"]
        if not methods or methods == data["actors"][actor]["animated"]:
            continue
        origins = {m: ROOT / group["reports"][m] if m in group["reports"] else dest for m in methods}
        columns = {}
        matrices, luts = {}, {}
        for folder in dict.fromkeys(origins.values()):
            report = data if folder == dest else load_report(folder)
            columns[folder] = report["actors"][actor]["animated"]
        for m in group["reports"]:
            calibration = read(origins[m] / "results" / actor / m / "calibration.json")
            matrices[m] = np.asarray(calibration["matrix"])
            luts[m] = lookup(calibration["color"])
        for kind, count in (("expressions", len(cues)), ("release", 4 * (FPS + 1))):
            filename = f"{actor}-{kind}.mp4"
            path = dest / "Media/videos/comparison" / filename
            with ExitStack() as stack:
                inputs = {p: _decode(stack, p / "Media/videos" / filename, count) for p in columns}
                if ffmpeg:
                    stream = stack.enter_context(encode(path, ffmpeg, len(methods)))
                else:
                    published = _decode(stack, path, count)
                for i in range(count):
                    frames = {p: cap.read()[1] for p, cap in inputs.items()}
                    tiles = []
                    for m in methods:
                        folder = origins[m]
                        image, tracks = frames[folder], columns[folder]
                        if image is None:
                            raise ValueError(f"Missing {filename} frame {i}: {folder}")
                        if image.shape[:2] == (SIZE + 48, SIZE * len(tracks)):
                            x = tracks.index(m) * SIZE
                            tile = image[:, x : x + SIZE]
                        elif tracks == [m] and image.shape[:2] in ((554, 1024), (554, 512)):
                            # Native front (+ optional side view) with a 42 px footer.
                            front = project(image[:512, :512], matrices[m], luts[m])
                            label = (f"{i:03d}  {cues[i]}" if kind == "expressions"
                                     else f"03 to 01   {i // 4:02d} / 24   |   1/4 speed")
                            tile = plate(front, m, label, names=data["names"])
                        else:
                            raise ValueError(f"Unknown playback layout: {folder}/{filename}")
                        tiles.append(tile)
                    if ffmpeg:
                        stream.write(np.hstack(tiles).tobytes())
                    else:
                        frame = published.read()[1]
                        if frame is None or frame.shape != (SIZE + 48, len(methods) * SIZE, 3):
                            raise ValueError(f"Missing comparison tile: {path} frame {i}")
                        for m, src, dst in zip(methods, tiles, np.hsplit(frame, len(tiles)), strict=True):
                            if cv2.PSNR(src, dst) < 34:
                                raise ValueError(f"Out-of-sync comparison: {path} {m} frame {i}")
