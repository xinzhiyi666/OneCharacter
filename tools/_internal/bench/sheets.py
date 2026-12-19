"""Paper comparison plates made from the exact registered benchmark selections."""

from io import BytesIO

import cv2
import numpy as np
from PIL import Image

from .camera import compose, project
from .ears import CROPS as EAR_CROPS
from .ears import low_point
from .photometry import CHANNELS
from .protocol import ROOT, SIZE, read
from .references import load_image
from .regions import EYE_CROP, MOUTH_CROP

COMPARISON_PLATES = (
    ("psnr", "Face PSNR", "comparison", 304, 304),
    ("eyes_psnr", "Eyes + brows PSNR", "eyes-comparison", 416, 184),
    ("mouth_psnr", "Mouth PSNR", "mouth-comparison", 288, 246),
    ("ears_psnr", "Ears PSNR", "ears-comparison", 290, 235),
    ("contour_px", "Lower face", "contours-comparison", 316, 220),
)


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


def comparison_sheets(folder, actor, cues, columns, outlines, ears, *, verify=False):
    """Each column supplies a title, report root and scored rows indexed by cue."""
    # Keep both actors at the same display scale. Only the preview is resampled.
    n = len(columns) + 1
    for field, kind, suffix, width, height in COMPARISON_PLATES:
        crop = {"eyes_psnr": EYE_CROP, "mouth_psnr": MOUTH_CROP}.get(field)
        jaw = field == "contour_px"
        ear = field == "ears_psnr"
        step = height + 38
        canvas = np.full((74 + step * len(cues), 24 + (width + 8) * n, 3), (29, 26, 24), np.uint8)
        _text(canvas, f"{actor.title()}  /  {kind}", 16, 39, 0.79, True)
        if (jaw or ear) and n == 2:
            _text(canvas, "Gold: 2D   /   Teal: 3D", canvas.shape[1] - 225, 39, 0.51)
        elif jaw:
            _text(canvas, "Gold dashes: 2D   /   Teal: model   /   Lower is better", 388, 39, 0.53)
        elif ear:
            _text(canvas, "Gold: 2D   /   Teal: model   /   Rings: visible ear lows", 344, 39, 0.51)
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
                if crop:
                    # Identical window in 384 px reference space; no second pose or camera fit.
                    image = image[crop]
                elif jaw:
                    draw_contours(image, outlines[ref], outlines.get(key))
                    image = image[160:380, 34:350]
                elif ear:
                    for side, line in enumerate(ears[ref]):
                        if line is not None:
                            model = ears[key][side] if key else None
                            draw_contours(image, line, model)
                            for arc, color in ((model, (190, 247, 0)), (line, (21, 191, 255))):
                                if arc is not None:
                                    point = tuple(np.rint(np.asarray(low_point(arc)) * 16).astype(np.int32))
                                    cv2.circle(image, point, 3 * 16, color, 1, cv2.LINE_AA, 4)
                    image = np.hstack([image[c] for c in EAR_CROPS])
                    image[:, image.shape[1] // 2 - 1:image.shape[1] // 2 + 1] = (29, 26, 24)
                canvas[y : y + height, x : x + width] = cv2.resize(
                    image, (width, height), interpolation=cv2.INTER_LINEAR if crop else cv2.INTER_AREA
                )
        if unsupported:
            _text(canvas, "* No tongue control", canvas.shape[1] - 212, 38, 0.54)
        write_preview(folder / f"{actor}-{suffix}.webp", canvas, verify=verify)


def _eye_tile(image, trace, reference=False):
    """Render margins and the visible fold ribbon on the same registered crop."""
    crop = cv2.resize(image[130:186, 88:296], (624, 168), interpolation=cv2.INTER_CUBIC)
    if trace is not None:
        _draw_lids(crop, trace, reference)
    return crop


def _draw_lids(tile, trace, reference, *, dashed=False):
    color = (35, 199, 255) if reference else (192, 251, 33)
    # Pixel-centre mapping for the 3x preview, never for the metric.
    def points(curve):
        return np.rint((3 * (np.asarray(curve) - [88, 130]) + 1) * 16).astype(np.int32)

    def stroke(line):
        lines = [line[j:j + 3] for j in range(0, len(line) - 1, 4)] if dashed else [line]
        cv2.polylines(tile, lines, False, color, 1, cv2.LINE_AA, 4)

    for i, branch in enumerate(trace["folds"]):
        top, bottom = [points(v) for v in trace["rims"][2 * i:2 * i + 2]]
        fold = points(branch)
        if not dashed and not np.array_equal(top, fold):
            tint = tile.copy()
            cv2.fillPoly(tint, [np.vstack((top, fold[::-1]))], color, cv2.LINE_AA, 4)
            cv2.addWeighted(tint, 0.19, tile, 0.81, 0, dst=tile)
        stroke(top)
        if not np.array_equal(top, bottom):
            stroke(bottom)
        if not np.array_equal(top, fold):
            stroke(fold)
        if trace.get("rolls") and trace["rolls"][i]:
            stroke(points(trace["rolls"][i]))
            if trace["lows"][i] is not None:
                center = tuple(points(trace["lows"][i]))
                cv2.circle(tile, center, 5 * 16, color, 2, cv2.LINE_AA, 4)
        for key in ("apices", "lid_lows"):
            if trace.get(key) and trace[key][i] is not None:
                center = tuple(points(trace[key][i]))
                cv2.circle(tile, center, 5 * 16, color, 2, cv2.LINE_AA, 4)


def eyelid_sheet(folder, actor, cues, columns, traces, *, verify=False):
    """Keep older, unscored methods out of the eye contour comparison."""
    columns = [(title, root, rows) for title, root, rows in columns
               if any("eye_contour_px" in r for r in rows.values())]
    if not columns:
        return
    step, pitch = 207, 632
    count = 1 + len(columns) + int(len(columns) == 1)
    canvas = np.full((74 + step * len(cues), 24 + pitch * count, 3), (29, 26, 24), np.uint8)
    _text(canvas, f"{actor.title()}  /  Eye contour", 16, 39, 0.79, True)
    _text(canvas, "Gold: 2D   /   Teal: 3D   /   Rings: upper peaks, lower lid and roll lows   /   Tint: visible fold", 460, 39, 0.62)
    for i, cue in enumerate(cues):
        y = 96 + step * i
        key = f"Media/images/{actor}/ref/{cue[:2]}.png"
        ref = traces[key]
        _text(canvas, f"2D input   /   {cue}", 16, y - 10, 0.56, True)
        png = load_image(folder / actor / "ref" / (cue[:2] + ".png"))
        canvas[y:y + 168, 16:640] = _eye_tile(png, ref, True)
        for j, (title, root, rows) in enumerate(columns, 1):
            if cue not in rows:
                continue
            row = rows[cue]
            trace = traces[row["image"]]
            error = row["eye_contour_px"]
            label = "n/a" if error == "" else f"{error:.2f} px"
            x = 16 + j * pitch
            roll = row.get("roll_contour_px", "")
            low = "n/a" if roll == "" else f"{roll:.2f} px"
            _text(canvas, f"{title}   /   Lid {label}   /   Roll {low}", x, y - 10, 0.56)
            canvas[y:y + 168, x:x + 624] = _eye_tile(load_image(root / row["image"]), trace)
            if len(columns) == 1 and ref is not None and trace is not None:
                x += pitch
                _text(canvas, "Registered overlay   /   2D dashed", x, y - 10, 0.56)
                overlay = canvas[y:y + 168, x:x + 624]
                _draw_lids(overlay, trace, False)
                _draw_lids(overlay, ref, True, dashed=True)
    write_preview(folder / f"{actor}-eye-contours-comparison.webp", canvas, verify=verify)


def _draw_brows(tile, trace, reference=False):
    color = (15, 218, 255) if reference else (192, 251, 33)
    for brow in trace or ():
        if not brow:
            continue
        if brow.get("peak") is not None:
            peak = 3 * (np.asarray(brow["peak"]) - [72, 96]) + 1
            cv2.circle(tile, tuple(np.rint(peak * 16).astype(np.int32)), 5 * 16, color, 2, cv2.LINE_AA, 4)
        hidden = np.asarray(brow["hidden"])
        visible = ~hidden | ((np.arange(len(hidden)) // 2) % 2 == 0)
        visible[-2:] = True  # Keep the tip where the two edges converge.
        spans = np.flatnonzero(np.diff(np.r_[False, visible, False])).reshape(-1, 2)
        for edge in ("top", "bottom"):
            path = np.rint((3 * (np.asarray(brow[edge]) - [72, 96]) + 1) * 16).astype(np.int32)
            cv2.polylines(tile, [path[i:j + 1] for i, j in spans], False, color, 1, cv2.LINE_AA, 4)


def brow_sheet(folder, actor, cues, columns, traces, *, uncovered=None, verify=False):
    """Review each winning frame, without treating inferred ends as measured error."""
    visible = []
    traces = dict(traces)
    for name, root, rows in columns:
        traced = {cue: r for cue, r in rows.items() if r["image"] in traces}
        if not traced:
            continue
        visible.append((name, root, traced))
        if uncovered:
            bare = {cue: uncovered[r["image"]] for cue, r in traced.items() if r["image"] in uncovered}
            if bare:
                traces.update({r["image"]: r["trace"] for r in bare.values()})
                visible.append((name + "   /   Hair hidden, not scored", root, bare))
    columns = visible
    if not columns:
        return
    pitch, step = 728, 255
    canvas = np.full((74 + step * len(cues), 24 + pitch * (1 + len(columns)), 3), (29, 26, 24), np.uint8)
    _text(canvas, f"{actor.title()}  /  Brow contour", 16, 39, 0.79, True)
    _text(canvas, "Gold: 2D   /   Teal: 3D   /   Ring: brow peak   /   Dashed: hidden or inferred, not scored", 460, 39, 0.62)
    for i, cue in enumerate(cues):
        y = 96 + step * i
        ref = f"Media/images/{actor}/ref/{cue[:2]}.png"
        tiles = [(f"2D input   /   {cue}", folder / actor / "ref" / (cue[:2] + ".png"), ref)]
        for title, root, rows in columns:
            row = rows.get(cue)
            if row and "brow_contour_px" in row:
                error = row["brow_contour_px"]
                title += "   /   " + ("n/a" if error == "" else f"{error:.2f} px")
            tiles.append((title, root / row["image"], row["image"]) if row else None)
        for j, item in enumerate(tiles):
            if item is None:
                continue
            label, path, key = item
            x = 16 + j * pitch
            _text(canvas, label, x, y - 10, 0.56, j == 0)
            crop = cv2.resize(load_image(path)[96:168, 72:312], (720, 216), interpolation=cv2.INTER_CUBIC)
            _draw_brows(crop, traces[key], j == 0)
            canvas[y:y + 216, x:x + 720] = crop
    write_preview(folder / f"{actor}-brow-contours-comparison.webp", canvas, verify=verify)


def write_preview(target, canvas, *, verify=False):
    """Encode only presentation plates; all measurements use lossless sources."""
    if target.suffix != ".webp":
        raise ValueError(f"Expected a WebP preview: {target}")
    buffer = BytesIO()
    image = Image.fromarray(cv2.cvtColor(canvas, cv2.COLOR_BGR2RGB))
    image.save(buffer, format="WEBP", quality=90, method=2)
    encoded = buffer.getvalue()
    if verify:
        # Re-encode the source canvas, never a decoded lossy preview.
        if not target.is_file() or target.read_bytes() != encoded:
            raise ValueError(f"Stale comparison sheet: {target}")
    else:
        target.write_bytes(encoded)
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
        reports = group.get("reports", {})
        source = ROOT / reports[method] if method in reports else dest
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
    write_preview(gallery / f"{actor}-calibration.webp", canvas, verify=verify)
