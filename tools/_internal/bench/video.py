"""Matched-camera review videos. Metrics use the original frames, not this encode."""

import subprocess
from contextlib import contextmanager

import cv2
import numpy as np

from .camera import FRONT, project
from .protocol import FPS, SIZE, controls, read, stem
from .references import load_image

TITLES = {
    "manual": "Manual v02",
    "rodin": "Rodin scans",
    "tps": "TPS projection",
    "proxy": "2.5D puppet",
}


def fixed_image(out, index, matrix):
    return project(load_image(out / "frames" / (stem(index, FRONT) + ".png")), matrix)


def plate(image, method, label):
    tile = cv2.copyMakeBorder(image, 0, 48, 0, 0, cv2.BORDER_CONSTANT, value=(33, 31, 30))
    for text, y, size, color in [
        (TITLES[method], SIZE + 20, 0.50, (245, 245, 245)),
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
    matrices = {m: np.asarray(read(root / m / "calibration.json")["matrix"]) for m in methods}
    indices = {m: read(root / m / "frames/index.json")["first"] for m in methods}
    folder = media / "videos"
    _, values, cues = controls()
    with encode(folder / (root.name + "-expressions.mp4"), ffmpeg, len(methods)) as stream:
        for i in range(len(values)):
            tiles = [
                plate(fixed_image(root / m, indices[m][i], matrices[m]), m, f"{i:03d}  {cues[i]}")
                for m in methods
            ]
            stream.write(np.hstack(tiles).tobytes())
    with encode(folder / (root.name + "-release.mp4"), ffmpeg, len(methods)) as stream:
        for i in range(FPS + 1):
            tiles = [
                plate(
                    project(load_image(root / m / f"release/{i:02d}.png"), matrices[m]),
                    m,
                    f"03 to 01   {i:02d} / 24   |   1/4 speed",
                )
                for m in methods
            ]
            stream.write(np.hstack(tiles).tobytes() * 4)
