"""Paper comparison plates made from the exact registered benchmark selections."""

import cv2
import numpy as np

from .camera import compose, project
from .photometry import CHANNELS
from .protocol import ROOT, SIZE, read
from .references import load_image
from .regions import EYE_CROP


def _text(canvas, value, x, y, scale, accent=False):
    color = (195, 225, 117) if accent else (239, 236, 233)
    cv2.putText(canvas, value, (x, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)


def draw_contours(image, reference, result=None):
    """Gold dashes are always the 2D input; teal is the image's own visible jaw."""
    if result is not None:
        line = np.rint(np.asarray(result) * 16).astype(np.int32)
        cv2.polylines(image, [line], False, (190, 247, 0), 1, cv2.LINE_AA, 4)
    if reference is not None:
        line = np.rint(np.asarray(reference) * 16).astype(np.int32)
        dashes = [line[i : i + 3] for i in range(0, len(line) - 2, 4)]
        cv2.polylines(image, dashes, False, (21, 191, 255), 1, cv2.LINE_AA, 4)
    return image


def comparison_sheets(folder, actor, cues, columns, outlines, *, verify=False):
    """Each column supplies a title, report root and scored rows indexed by cue."""
    # Keep both actors at the same display scale. Only the preview is resampled.
    n = len(columns) + 1
    for field, kind, suffix, width, height in (
        ("psnr", "Face PSNR", "comparison", 304, 304),
        ("eyes_psnr", "Eyes + brows PSNR", "eyes-comparison", 416, 184),
        ("contour_px", "Lower face", "contours-comparison", 316, 220),
    ):
        eyes = field == "eyes_psnr"
        jaw = field == "contour_px"
        step = height + 38
        canvas = np.full((74 + step * len(cues), 24 + (width + 8) * n, 3), (29, 26, 24), np.uint8)
        _text(canvas, f"{actor.title()}  /  {kind}", 16, 39, 0.79, True)
        if jaw:
            _text(canvas, "Gold dashes: 2D   /   Teal: model   /   Lower is better", 388, 39, 0.53)
        unsupported = False
        for i, cue in enumerate(cues):
            y = 96 + step * i
            ref = f"Media/images/{actor}/ref/{cue[:2]}.png"
            tiles = [(f"2D input   /   {cue}", folder / actor / "ref" / (cue[:2] + ".png"), None)]
            for title, root, rows in columns:
                if cue not in rows:
                    tiles.append(None)
                    continue
                row = rows[cue]
                mark = "" if row["supported"] else " *"
                unsupported |= bool(mark)
                value = row[field]
                unit = "px" if jaw else "dB"
                score = f"{value:.2f} {unit}" if value != "" else "n/a"
                tiles.append((f"{title}   /   {score}{mark}", root / row["image"], row["image"]))
            for j, tile in enumerate(tiles):
                if tile is None:
                    continue
                caption, path, key = tile
                x = 16 + (width + 8) * j
                _text(canvas, caption, x, y - 10, 0.55, j == 0)
                image = load_image(path)
                if eyes:
                    # Identical window in 384 px reference space; no second pose or camera fit.
                    image = image[EYE_CROP]
                elif jaw:
                    draw_contours(image, outlines[ref], outlines.get(key))
                    image = image[160:380, 34:350]
                canvas[y : y + height, x : x + width] = cv2.resize(
                    image, (width, height), interpolation=cv2.INTER_LINEAR if eyes else cv2.INTER_AREA
                )
        if unsupported:
            _text(canvas, "* No tongue control", canvas.shape[1] - 212, 38, 0.54)
        target = folder / f"{actor}-{suffix}.png"
        _write(target, canvas, verify)


def _write(target, canvas, verify):
    if verify:
        if not np.array_equal(load_image(target), canvas):
            raise ValueError(f"Stale comparison sheet: {target}")
    else:
        ok, png = cv2.imencode(".png", canvas, [cv2.IMWRITE_PNG_COMPRESSION, 7])
        if not ok:
            raise ValueError(f"Cannot write comparison sheet: {target}")
        png.tofile(target)
        print("Comparison sheet:", target)


def calibration_sheet(dest, actor, group, scores, names, *, verify=False):
    """One row per asset at its scored camera, with no second frame or view search."""
    rows = [r for r in scores if r["actor"] == actor and (r["mode"] == "scan" or r["cue"].startswith("01"))]
    width = SIZE + 12
    step = SIZE + 60
    gallery = dest / "Media/images"
    canvas = np.full((54 + step * len(rows), 20 + 3 * width, 3), (29, 26, 24), np.uint8)
    _text(canvas, f"{actor.title()}  /  Color calibration", 16, 34, 0.76, True)
    _text(canvas, "Same scored frame and camera   /   Linear RGB gains", 488, 34, 0.58)
    for i, r in enumerate(rows):
        method, cue = r["method"], r["cue"][:2]
        source = ROOT / group["reports"][method] if method in group["reports"] else dest
        config = read(source / "results" / actor / method / "calibration.json")
        base = config["matrices"][str(int(cue))] if r["mode"] == "scan" else config["matrix"]
        matrix = compose(np.array(base), [r[k] for k in ("dx", "dy", "zoom", "roll")])
        raw = project(load_image(dest / r["render"]), matrix)
        ref = load_image(gallery / actor / "ref" / f"{cue}.png")
        result = load_image(dest / r["image"])
        y = 94 + i * step
        gains = " / ".join(f"{r[k]:.3f}" for k in CHANNELS)
        _text(canvas, f"2D input   /   {r['cue']}", 16, y - 12, 0.59, True)
        _text(canvas, f"{names[method]}   /   Raw {r['raw_psnr']:.2f} dB", 16 + width, y - 12, 0.56)
        _text(canvas, f"{gains}    {r['psnr']:.2f} dB", 16 + 2 * width, y - 12, 0.57)
        for j, pic in enumerate((ref, raw, result)):
            x = 16 + j * width
            canvas[y : y + SIZE, x : x + SIZE] = pic
    _write(gallery / f"{actor}-calibration.png", canvas, verify)
