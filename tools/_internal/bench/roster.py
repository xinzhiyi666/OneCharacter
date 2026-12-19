"""Select published, comparable rigs per identity without changing any source measurements."""

import json
import re
from pathlib import Path
from shutil import copyfile

from .photometry import PROTOCOL
from .protocol import HUMANOIT_ROOT, ROOT, read, rows, save_csv, sha, stem
from .readiness import GATE_LABELS, evaluate_gates

TABLES = ("scores", "summary", "response", "temporal", "readiness", "neck", "archived")


def load_report(folder):
    text = (folder / "data.js").read_text(encoding="utf-8").strip()
    return json.loads(text.removeprefix("const DATA = ").removesuffix(";"))


def key(row):
    return row["actor"], row["method"]


def eligible(checks):
    """Never promote a whole method just because a single character passed."""
    passed, seen = set(), set()
    for row in checks:
        pair = key(row)
        gates = evaluate_gates(row)
        if pair in seen or any(str(row[k]) != str(gates[k]) for k in gates):
            raise ValueError(f"Duplicate or inconsistent head checks: {pair}")
        seen.add(pair)
        if gates["gates_passed"] == len(GATE_LABELS):
            passed.add(pair)
    return passed


def collect(data):
    """Keep imported rows separate from the local run and ignore nested comparison rows."""
    from .audit import check_table

    main = ROOT / "benchmark"
    actors = data["actors"]
    passing = eligible(data["readiness"])
    groups = {}
    for actor, info in actors.items():
        animated = [m for m in info["animated"] if (actor, m) in passing]
        groups[actor] = dict(
            animated=animated, anchors=info["anchors"], reports={},
            sources={m: info["sources"][m] for m in [*animated, "rodin"] if m in info["methods"]},
            traces={m: info["traces"][m] for m in animated},
        )
    extra = dict(actors=groups, names={}, landmarks={}, outlines={}, **{table: [] for table in TABLES})
    reports = (ROOT / "experiments").glob("*/results/readiness.csv")
    for path in sorted(reports, key=lambda path: (path.parents[1].name != "metahuman", path)):
        folder = path.parents[1]
        selected = {pair for pair in eligible(rows(path)) if pair[0] in groups}
        if not selected and folder != HUMANOIT_ROOT:
            continue
        source = load_report(folder)
        if folder == HUMANOIT_ROOT:
            from . import portrait_scores

            portrait_scores.review(folder, source, verify=True)
            measurements = source["numbers"]
            passing_portraits = eligible(measurements["readiness"])
            if passing_portraits:
                extra["numbers"] = {
                    k: [r for r in values if key(r) in passing_portraits]
                    for k, values in measurements.items()
                }
                extra["portrait_inputs"] = {a: source["portrait_inputs"][a] for a, _ in sorted(passing_portraits)}
                extra["names"][portrait_scores.METHOD] = source["names"][portrait_scores.METHOD]
        if source["cues"] != data["cues"]:
            raise ValueError(f"Different expression timeline: {folder}")
        for table in TABLES:
            check_table(folder, table, source[table])
            extra[table].extend(r for r in source[table] if key(r) in selected)
        for actor, method in sorted(selected):
            local = actors[actor]
            group = groups[actor]
            info = source["actors"][actor]
            if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", method)
                    or method in local["methods"] or method in group["animated"]):
                raise ValueError(f"Invalid or duplicate comparison track: {actor}/{method}")
            plan = f"results/{actor}/ref/plan.json"
            if (method not in info["animated"] or info["anchors"] != local["anchors"]
                    or sha(folder / plan) != sha(main / plan)):
                raise ValueError(f"Different benchmark references: {folder}/{actor}/{method}")
            # The same landmarks and selected frames can still use different PSNR regions.
            atlas = f"Media/images/{actor}/ref/regions.png"
            if sha(folder / atlas) != sha(main / atlas):
                raise ValueError(f"Different regional PSNR masks: {folder}/{actor}/{method}")
            calibration = read(folder / "results" / actor / method / "calibration.json")
            if calibration.get("color", {}).get("protocol") != PROTOCOL:
                raise ValueError(f"Rescore {actor}/{method} with the same neutral color protocol")
            name = source["names"][method]
            if extra["names"].setdefault(method, name) != name:
                raise ValueError(f"Conflicting method labels for {method}")
            group["animated"].append(method)
            group["sources"][method] = info["sources"][method]
            group["traces"][method] = info["traces"][method]
            group["reports"][method] = folder.relative_to(ROOT).as_posix() + "/"
            records = [r for r in source["scores"] if key(r) == (actor, method)]
            if [r["cue"] for r in records] != data["cues"]:
                raise ValueError(f"Incomplete expression evidence: {folder}/{actor}/{method}")
            for row in records:
                image = row["image"]
                if image in source["landmarks"]:
                    extra["landmarks"][image] = source["landmarks"][image]
                ref = f"Media/images/{actor}/ref/{row['cue'][:2]}.png"
                if source["outlines"][ref] != data["outlines"][ref]:
                    raise ValueError(f"Different reference contour: {folder}/{ref}")
                extra["outlines"][image] = source["outlines"][image]
                for part in ("eyelids", "brows", "ears"):
                    if part in data and part in source:
                        if source[part][ref] != data[part][ref]:
                            raise ValueError(f"Different reference {part} contours: {folder}/{ref}")
                        extra.setdefault(part, {})[image] = source[part][image]
                if "brows" in data and image in source.get("uncovered", {}):
                    extra.setdefault("uncovered", {})[image] = source["uncovered"][image]
    for actor, group in groups.items():
        group["methods"] = [*group["animated"], *(m for m in actors[actor]["methods"] if m == "rodin")]
        group["video_dir"] = "comparison/" if group["animated"] != actors[actor]["animated"] else ""
    return extra


def view(data):
    """The offline viewer and Markdown share the ordered roster, including static context."""
    extra = data.get("comparison")
    if data["suite"] != "benchmark" or not extra:
        return data
    groups = extra["actors"]
    order = {(a, m): i for a, g in groups.items() for i, m in enumerate(g["methods"])}
    result = dict(data, actors=groups, landmarks={**data["landmarks"], **extra["landmarks"]})
    result["outlines"] = {**data["outlines"], **extra["outlines"]}
    for part in ("eyelids", "brows", "ears"):
        if part in data:
            result[part] = {**data[part], **extra.get(part, {})}
    if "numbers" in extra:
        result["numbers"] = extra["numbers"]
        result["portrait_inputs"] = extra["portrait_inputs"]
    if "uncovered" in extra:
        result["uncovered"] = {**data.get("uncovered", {}), **extra["uncovered"]}
    for table in TABLES:
        combined = [r for r in data[table] + extra[table] if key(r) in order]
        result[table] = sorted(combined, key=lambda r: (r["actor"], order[key(r)]))
    return result


def experiment_plates(dest, data, *, verify=False):
    """Share passing public plates. Keep rejected fits and private studies local."""
    from .sheets import COMPARISON_PLATES, brow_sheet, calibration_sheet, comparison_sheets

    main = ROOT / "benchmark"
    reference = view(load_report(main))
    passing = eligible(data["readiness"])
    for actor, info in data["actors"].items():
        if data["cues"] != reference["cues"]:
            raise ValueError(f"Different comparison timeline: {dest}")
        for source in (f"results/{actor}/ref/plan.json", f"Media/images/{actor}/ref/regions.png"):
            if sha(dest / source) != sha(main / source):
                raise ValueError(f"Different reference or masks: {source}")
        calibration_sheet(dest, actor, info, data["scores"], data["names"], verify=verify)
        # The public 3D track is already included by collect() whenever it passes.
        # A private run can have the same method names but different selections.
        shared = dest == HUMANOIT_ROOT and (actor, "humanoit-3d") in passing
        if verify:
            if info.get("shared_plates", False) != shared:
                raise ValueError(f"Wrong comparison plate source for {actor}")
        elif shared:
            info["shared_plates"] = True
        else:
            info.pop("shared_plates", None)
        if shared:
            # Drop only the six generated plates left by a previously failing fit.
            suffixes = [suffix for _, _, suffix, _, _ in COMPARISON_PLATES]
            for suffix in [*suffixes, "brow-contours-comparison"]:
                rel = Path("Media/images") / f"{actor}-{suffix}.webp"
                if verify:
                    if (dest / rel).exists() or not (main / rel).is_file():
                        raise ValueError(f"Missing or duplicated shared plate: {rel}")
                else:
                    (dest / rel).unlink(missing_ok=True)
            continue

        columns = []
        for method in ("manual", "metahuman", *info["methods"], "rodin"):
            own = method in info["methods"]
            report, root = (data, dest) if own else (reference, main)
            rows = {r["cue"]: r for r in report["scores"] if key(r) == (actor, method)}
            if not rows:
                continue
            label = report["names"][method]
            if own:
                row = next(r for r in data["readiness"] if key(r) == (actor, method))
                label += f" {row['gates_passed']}/5"
            columns.append((label, root, rows))
        comparison_sheets(
            dest / "Media/images", actor, data["cues"], columns,
            reference["outlines"] | data["outlines"], reference["ears"] | data["ears"], verify=verify,
        )
        brow_sheet(
            dest / "Media/images", actor, data["cues"], columns, reference["brows"] | data["brows"],
            uncovered=reference.get("uncovered", {}) | data.get("uncovered", {}), verify=verify,
        )


def media(extra):
    """Only mirror referenced stills; Git shares their blobs with the originating report."""
    for row in extra["scores"]:
        actor, method = key(row)
        folder = ROOT / extra["actors"][actor]["reports"][method]
        stills = [(row["image"], row["sha256"]), (row["render"], row["render_sha256"])]
        review = extra.get("uncovered", {}).get(row["image"])
        if review:
            stills.append((review["image"], review["sha256"]))
        for rel, digest in stills:
            if (not Path(rel).is_relative_to(f"Media/images/{actor}/{method}")
                    or ".." in Path(rel).parts or sha(folder / rel) != digest):
                raise ValueError(f"Invalid comparison image: {folder}/{rel}")
            yield rel, folder / rel
    for actor, group in extra["actors"].items():
        for method, origin in group["reports"].items():
            anchor = stem(0, (0, 0)) + ".png"
            rel = f"Media/images/{actor}/{method}/native/{anchor}"
            yield rel, ROOT / origin / rel
            for name in ("readiness", "face-mask", "mouth-probe"):
                rel = f"Media/images/{actor}/{method}/{name}.png"
                yield rel, ROOT / origin / rel


def publish_tables(dest, data, *, verify=False):
    """Provide the actual cross-method rows for downloads without overwriting native CSVs."""
    from .audit import check_table
    from .sheets import brow_sheet, calibration_sheet, comparison_sheets, eyelid_sheet

    report = view(data)
    for rel, source in media(data["comparison"]):
        target = dest / rel
        if not target.resolve().is_relative_to((dest / "Media/images").resolve()):
            raise ValueError(f"Invalid comparison path: {target}")
        if target.is_file() and sha(source) == sha(target):
            continue
        if verify:
            raise ValueError(f"Missing or stale comparison evidence: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, target)
    for actor, group in report["actors"].items():
        columns = []
        for method in group["methods"]:
            selected = {r["cue"]: r for r in report["scores"] if key(r) == (actor, method)}
            columns.append((report["names"][method], dest, selected))
        if columns:
            comparison_sheets(dest / "Media/images", actor, report["cues"], columns, report["outlines"],
                              report["ears"], verify=verify)
            if "eyelids" in report:
                eyelid_sheet(dest / "Media/images", actor, report["cues"], columns, report["eyelids"], verify=verify)
            if "brows" in report:
                brow_sheet(dest / "Media/images", actor, report["cues"], columns, report["brows"],
                           uncovered=report.get("uncovered"), verify=verify)
            calibration_sheet(dest, actor, group, report["scores"], report["names"], verify=verify)
    for table in TABLES:
        if table == "archived":
            continue
        records = report[table] + report.get("numbers", {}).get(table, [])
        # Some experiments store the hash of the probe in readiness.json, not in the CSV.
        fields = dict.fromkeys(k for row in records for k in row)
        records = [{k: row.get(k) for k in fields} for row in records]
        name = "comparison/" + table
        if verify:
            check_table(dest, name, records)
        elif records:
            save_csv(dest / f"results/{name}.csv", records)
        else:
            (dest / f"results/{name}.csv").unlink(missing_ok=True)
