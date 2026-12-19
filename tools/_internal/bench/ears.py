"""Visible ear contours. Only the reference's pixels may enter camera fitting."""

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d

from . import contours
from .protocol import SIZE


# The two crops are deliberately separate. A hidden ear must not dilute LPIPS
# with an extra neutral tile or share a convolutional boundary with the other ear.
CROPS = (np.s_[104:292, :116], np.s_[104:292, -116:])


def _side(image, jaw):
    """Work from the outside in, using the cheek only as a medial search limit."""
    y, x = np.ogrid[:SIZE, :SIZE]
    cheek = np.interp(y[:, 0], jaw[:4, 1], jaw[:4, 0])[:, None]
    dy = y - jaw[0, 1]
    roi = (dy >= -59) & (dy <= 74) & (x >= 14) & (x < cheek - 3)

    # These registered portraits have warm pinnae against dark hair or a
    # low-chroma backdrop. Require both chroma and a connected, lit interior:
    # isolated hair glints, the backdrop and a tiny exposed lobe are not rims.
    b, g, r = cv2.split(cv2.GaussianBlur(image.astype(np.float32), (5, 5), 0.82))
    skin = (r - g > np.maximum(21, 0.151 * r)) & (r - b > np.maximum(33, 0.22 * r)) & (r > 77)
    mask = cv2.morphologyEx(np.uint8(roi & skin), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    for i in np.argsort(-stats[:, cv2.CC_STAT_AREA]):
        if i == 0:
            continue
        left, top, width, height, area = stats[i]
        if left <= 15 or left + width < jaw[0, 0] - 14 or width < 11 or height < 35 or area < 205:
            continue
        if top > jaw[0, 1] + 8 or top + height < jaw[0, 1] + 14:
            continue
        region = labels == i
        widths = region.sum(axis=1)
        if np.count_nonzero(r[region] > 130) < 120 or np.count_nonzero(widths >= 9) < 20:
            continue

        # Only the visible helix down to the lobe, never a chord along the
        # attachment to the cheek. Do not bridge abrupt jumps through hair.
        rows = np.flatnonzero(widths >= 4)
        rows = np.arange(rows[0], rows[-1] + 1)
        edge = region[rows].argmax(axis=1)
        breaks = np.flatnonzero(np.abs(np.diff(edge)) >= 10) + 1
        rows = max(np.split(rows, breaks), key=len)
        if len(rows) < 30:
            continue
        region[:rows[0]] = False
        region[rows[-1] + 1:] = False
        # A loop of warm hair strands can surround a hollow patch. Require at
        # least one full SSIM window of connected skin inside the retained arc.
        if not cv2.erode(np.uint8(region), np.ones((11, 11), np.uint8)).any():
            continue
        edge = region[rows].argmax(axis=1).astype(np.float64)
        # A visible pinna curves back towards the cheek at the lobe. A lock
        # of hair leading out to an isolated lobe has the reverse slope.
        quarter = len(edge) // 4
        if edge[-quarter:].mean() <= edge[:quarter].mean():
            continue
        edge = cv2.GaussianBlur(edge[:, None], (1, 9), 1.65, borderType=cv2.BORDER_REPLICATE).ravel()
        return np.column_stack((edge, rows)), region
    return None, None


def _ramp(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _radial_path(cost):
    """Minimize the sum of edge costs and squared radius changes along the arc."""
    bins = np.arange(cost.shape[1])
    transition = .12 * (bins[:, None] - bins)**2
    track = cost[0]
    parent = []
    for row in cost[1:]:
        scores = track[:, None] + transition
        prev = np.argmin(scores, axis=0)
        track = row + scores[prev, bins]
        parent.append(prev)
    path = [track.argmin()]
    for p in reversed(parent):
        path.append(p[path[-1]])
    return np.asarray(path[::-1])


def _lobule(image, jaw, upper, opposite_height):
    """A polar path can turn under the lobe, unlike one horizontal hit per row."""
    full = upper is not None and upper[:, 1].min() < jaw[0, 1] - 11
    if upper is None and opposite_height is None:
        return None, None
    x, y = jaw[2]
    if not full and opposite_height is not None:
        y = .4 * y + .6 * (jaw[0, 1] + opposite_height)
    center = np.array([x - 3, y - 16] if full else [x - 2, y - 14])
    theta = np.deg2rad(np.arange(-17, 113, 2))
    directions = np.column_stack((-np.cos(theta), np.sin(theta)))
    radii = np.arange(3, 47, dtype=np.float32)
    b, g, r = cv2.split(cv2.GaussianBlur(image[:300, :144].astype(np.float32), (7, 7), 1.3))
    warmth = np.minimum(r, 2.05 * (r - b) + 1.55 * (r - g))

    def sample(offset):
        pts = center + directions[:, None, :] * (radii + offset)[None, :, None]
        return cv2.remap(warmth, pts.astype(np.float32), None, cv2.INTER_LINEAR)

    inner, outer = sample(-2.5), sample(2.5)
    evidence = np.minimum(1.3, (inner - outer) / 54) * _ramp(81, 121, inner)
    evidence += .28 * _ramp(90, 155, inner) * _ramp(132, 72, outer)
    evidence -= .6 * _ramp(48, 15, inner)
    initial = 10
    if upper is not None:
        initial = np.clip(center[0] - np.interp(center[1], upper[:, 1], upper[:, 0]), 7, 36)
    prior = initial + (16 - initial) * np.clip(np.sin(theta), 0, 1)
    penalty = .25 * ((radii - prior[:, None]) / (14 if full else 10))**2
    penalty += .46 * (np.clip(radii - initial - 3, 0, 30) / 6)**2 * _ramp(1.3, .24, theta)[:, None]
    if upper is not None:
        penalty += _ramp(.38, -.2, theta)[:, None] * ((radii - initial) / 4)**2
    ids = _radial_path(penalty - evidence)
    confidence = evidence[np.arange(len(ids)), ids]
    # Symmetry only initializes the height. Hair covering the other side
    # must still yield no contour when there is no local skin/background edge.
    bottom = (theta > .65) & (theta < 1.52)
    if not full and np.count_nonzero(confidence[bottom] > .33) < 5:
        return None, None
    coords = center + directions * gaussian_filter1d(radii[ids], 1.3)[:, None]
    good = (confidence > .21) & (theta > 1.02) & (coords[:, 0] < jaw[2, 0] + 4)
    end = np.flatnonzero(good)[-1] + 1 if good.any() else np.argmin(abs(theta - 1.44))
    if upper is not None:
        head = upper[upper[:, 1] < center[1]]
        if len(head):
            start = np.argmin(np.linalg.norm(coords[:22] - head[-1], axis=1))
            coords = np.vstack([head, coords[start:end]])
        else:
            coords = coords[:end]
    else:
        visible = np.flatnonzero((confidence > .18) & (theta < .93))
        coords = coords[visible[0] if len(visible) else 2:end]
    if len(coords) < 8 or np.ptp(coords[:, 0]) < 4:
        return None, None
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(coords, axis=0), axis=1))]
    at = np.linspace(0, s[-1], max(round(s[-1]), 2))
    arc = np.column_stack([np.interp(at, s, v) for v in coords.T])
    arc = gaussian_filter1d(arc, 1., axis=0, mode="nearest")

    # Close the mask along the cheek, but score only the outer arc as contour.
    rows = np.arange(arc[-1, 1], arc[0, 1], -1)
    inside = np.interp(rows, jaw[:5, 1], jaw[:5, 0]) - (2.6 if full else .65)
    edge = arc[:np.argmax(arc[:, 1]) + 1]
    inside = np.maximum(inside, np.interp(rows, np.maximum.accumulate(edge[:, 1]), edge[:, 0]))
    polygon = np.vstack([arc, np.column_stack([inside, rows])])
    mask = np.zeros((SIZE, SIZE), np.uint8)
    cv2.fillPoly(mask, [np.rint(polygon).astype(np.int32)], 255)
    return arc, mask != 0


def trace(image, jaw):
    """Return the two screen-side arcs and the union of their visible skin."""
    mask = np.zeros((SIZE, SIZE), np.uint8)
    if jaw is None:
        return [None, None], mask
    jaw = np.asarray(jaw, dtype=float)
    if jaw.shape != (len(contours.JAW), 2) or not np.isfinite(jaw).all():
        raise ValueError("Expected a finite registered jaw")
    sides = (image, image[:, ::-1])
    seeds = (jaw[::-1], jaw.copy())
    seeds[1][:, 0] = SIZE - 1 - seeds[1][:, 0]
    found = [_side(im, pts) for im, pts in zip(sides, seeds, strict=True)]
    arcs = []
    for i, step in enumerate((1, -1)):
        upper, original = found[i]
        other = found[1 - i][0]
        height = None if other is None else other[-1, 1] - seeds[1 - i][0, 1]
        arc, region = _lobule(sides[i], seeds[i], upper, height)
        # A partly shaded lobe can sit just below the absolute warmth floor.
        # Retry against the portrait's own exposure, never a mirrored mask.
        if arc is None and upper is None and height is not None:
            highlight = np.percentile(image[130:250, 105:279, 2], 90)
            if 0 < highlight < 214:
                exposed = cv2.convertScaleAbs(sides[i], alpha=min(1.10, 214 / highlight))
                arc, region = _lobule(exposed, seeds[i], None, height)
        if arc is None:
            arc, region = upper, original
        elif original is not None:
            cut = np.clip(round(seeds[i][2, 1] - 16), 0, SIZE - 1)
            region[:cut] = original[:cut]
        if arc is None:
            arcs.append(None)
            continue
        mask[:, ::step][region] = 255
        if step < 0:
            arc[:, 0] = SIZE - 1 - arc[:, 0]
        arcs.append(arc.round(2).tolist())
    return arcs, mask


def reference(image, pose):
    return trace(image, np.asarray(pose["points"])[contours.JAW])


def low_point(arc):
    """Find the lobe before any short return down the cheek, then centre its base."""
    points = np.asarray(arc, dtype=float)
    y = points[:, 1]
    # The trace runs from helix to cheek. Once the rim turns up by a full
    # pixel near the bottom, the following cheek edge is not another lobe.
    peak = y.max()
    low = 0
    for i, height in enumerate(y):
        if height > y[low]:
            low = i
        elif y[low] >= peak - 4 and y[low] - height >= 1:
            break
    near = y >= y[low] - .5
    left = low
    right = low
    while left and near[left - 1]:
        left -= 1
    while right + 1 < len(y) and near[right + 1]:
        right += 1
    return points[left:right + 1, 0].mean(), y[low]


def details(reference_arcs, view_arcs):
    """A missing prediction costs half the height of the visible reference rim."""
    errors = []
    matched = 0
    points = {}
    for side, target, predicted in zip(("left", "right"), reference_arcs, view_arcs, strict=True):
        prefix = f"ear_low_{side}_"
        points[prefix + "limit_px"] = points[prefix + "dx"] = points[prefix + "dy"] = ""
        if target is None:
            continue
        limit = float(np.ptp(np.asarray(target)[:, 1])) / 2
        points[prefix + "limit_px"] = round(limit, 3)
        if predicted is None:
            errors.append(limit)
        else:
            matched += 1
            errors.append(min(limit, contours.distance(target, predicted)))
            x, y = low_point(target)
            u, v = low_point(predicted)
            points[prefix + "dx"] = round(float(x - u if side == "left" else u - x), 2)
            points[prefix + "dy"] = round(float(v - y), 2)
    return dict(ear_contour_px=float(np.mean(errors)) if errors else "",
                ear_count=matched, ear_ref_count=len(errors), **points)
