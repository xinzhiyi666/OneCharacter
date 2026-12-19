"""Produce a companion report, a fixed-view index and links to exact scored pixels."""

import cv2
import numpy as np

from common import ROOT
from _internal.bench import markdown
from _internal.bench.references import load_image
from _internal.bench.sheets import brow_sheet, comparison_sheets, draw_contours, eyelid_sheet

BASE = ROOT / "benchmark"
NAME = "metahuman"


def label(frame, text, xy, scale=0.53, accent=False):
    cv2.putText(
        frame,
        text,
        xy,
        cv2.FONT_HERSHEY_SIMPLEX,
        scale,
        (195, 225, 117) if accent else (239, 236, 233),
        1,
        cv2.LINE_AA,
    )


def write_sheet(path, pixels):
    # The full-resolution comparison sheet exceeds 5 MiB at the default setting.
    ok, png = cv2.imencode(".png", pixels, [cv2.IMWRITE_PNG_COMPRESSION, 7])
    if not ok:
        raise ValueError(path)
    png.tofile(path)


def paired_regions(dest, actor, records, manual, lines):
    """Show the original surprise example, then every paired difference in cue order."""
    sample = next(r for r in records if r["cue"].startswith("05 "))
    reference = dest / "Media/images" / actor / "ref"
    picture = load_image(reference / "05.png")
    atlas = cv2.imdecode(np.fromfile(reference / "regions.png", np.uint8), cv2.IMREAD_UNCHANGED)
    mask = np.hsplit(atlas, len(records))[4]
    alpha = mask[:, :, 3:] / 510.0
    marked = np.rint(picture * (1 - alpha) + mask[:, :, :3] * alpha).astype(np.uint8)
    jaw = lines[f"Media/images/{actor}/ref/05.png"]
    cols = [("2D input / regions", draw_contours(marked, jaw))]
    for title, base, row in (("Manual v02", BASE, manual[sample["cue"]]), (markdown.TITLES[NAME], dest, sample)):
        cols.append((title, draw_contours(load_image(base / row["image"]), jaw, lines[row["image"]])))
    canvas = np.full((1032, 1740, 3), (29, 26, 24), np.uint8)
    label(canvas, actor.title() + " / Eyes, mouth, ears and jaw", (21, 36), 0.83, True)
    label(canvas, "05 Surprised", (1543, 35), 0.62)
    for j, (title, pic) in enumerate(cols):
        x = 386 + 326 * j
        label(canvas, title, (x, 75), 0.60)
        canvas[88:404, x : x + 316] = cv2.resize(pic, (316, 316), interpolation=cv2.INTER_AREA)
    label(canvas, "Gold: 2D / Teal: rig", (20, 493), 0.50)
    groups = [
        ("eyes_psnr", "Eyes + brows (dB)", (232, 202, 0)),
        ("mouth_psnr", "Mouth (dB)", (139, 114, 248)),
        ("ears_psnr", "Ears (dB)", (98, 219, 139)),
        ("contour_px", "Jaw contour (px)", (190, 247, 0)),
    ]
    for col, (_, title, color) in enumerate(groups):
        x = 270 + 366 * col
        cv2.rectangle(canvas, (x, 436), (x + 13, 449), color, -1)
        label(canvas, title, (x + 23, 450), 0.68)
        for j, name in enumerate(["Manual", "MetaHuman", "Change"]):
            label(canvas, name, (x + j * 122, 493), 0.52)
    for i, r in enumerate([*records, None]):
        y = 532 + 38 * i
        if r is None or i % 2 == 0:
            canvas[y - 26 : y + 10, 12:-12] = (44, 40, 37) if r else (67, 62, 54)
        label(canvas, r["cue"] if r else f"Mean / {len(records)} poses", (20, y), 0.56, r is None)
        for col, (field, _, _) in enumerate(groups):
            x = 270 + 366 * col
            pairs = [(manual[p["cue"]][field], p[field]) for p in ([r] if r else records)
                     if field != "ears_psnr" or p["ear_ref_count"]]
            if not pairs or any("" in pair for pair in pairs):
                label(canvas, "n/a", (x, y), 0.58)
                continue
            a, b = np.mean(pairs, axis=0)
            better = b < a if field == "contour_px" else b > a
            for j, value in enumerate((f"{a:.2f}", f"{b:.2f}", f"{b - a:+.2f}")):
                label(canvas, value, (x + j * 122, y), 0.58, j == 2 and better)
    label(
        canvas,
        "Change = MetaHuman minus Manual. Higher PSNR / lower contour error is better.",
        (20, 1009),
        0.55,
    )
    write_sheet(dest / f"Media/images/{actor}-regions.png", canvas)


def overview(dest, actors):
    """Fixed frontal peaks, not the separately selected best camera and frame."""
    poses = {"01": "Neutral", "03": "Laugh", "05": "Surprised", "07": "Sad", "11": "Blink"}
    size, step, pad = 226, 232, 146
    canvas = np.full((48 + len(actors) * (2 * step + 10), pad + step * len(poses), 3), (29, 26, 24), np.uint8)
    label(canvas, "Fixed view", (12, 31), 0.61, True)
    for i, (cue, title) in enumerate(poses.items()):
        x = pad + i * step
        label(canvas, title, (x, 31), 0.61)
        for row, actor in enumerate(actors):
            base = dest / "Media/images" / actor
            y = 48 + row * (2 * step + 10)
            for j, (kind, folder) in enumerate(
                [("2D input", base / "ref"), ("MetaHuman", base / NAME / "response")]
            ):
                top = y + j * step
                pic = load_image(folder / (cue + ".png"))
                canvas[top : top + size, x : x + size] = cv2.resize(
                    pic, (size, size), interpolation=cv2.INTER_AREA
                )
                if not i:
                    label(canvas, actor.title(), (12, top + 103), 0.65, True)
                    label(canvas, kind, (12, top + 131), 0.56)
    write_sheet(dest / "Media/images/overview.png", canvas)


def viewer(dest, doc):
    # Extend only the offline presentation. Keep reference rows out of OC scoring.
    template = (BASE / "index.html").read_text(encoding="utf-8")
    references = """
  $('face-sheet').href='Media/images/'+actor+'-comparison.png';
  $('eye-sheet').href='Media/images/'+actor+'-eyes-comparison.png';
  $('mouth-sheet').href='Media/images/'+actor+'-mouth-comparison.png';
  $('ear-sheet').href='Media/images/'+actor+'-ears-comparison.png';
  $('jaw-sheet').href='Media/images/'+actor+'-contours-comparison.png';
  $('blink-detail').href='Media/images/'+actor+'-eyes.png';
  if(method==='all'){
    for(const key of ['manual','rodin']){
      const row=DATA.comparison.pictures.find(r=>r.actor===actor&&r.cue===cue&&r.method===key);
      if(!row) continue;
      const src=repo+'benchmark/'+row.image;
      DATA.landmarks[src]=row.points;
      DATA.outlines[src]=row.outline;
      DATA.ears[src]=row.ears;
      const support=row.supported?'':' · <span class="warn">No tongue</span>';
      const frame=row.frame==null?'Static scan':'F'+row.frame;
      const tile=scored(src,names[key],row,frame+support);
      if(key==='manual')pictures.splice(1,0,tile);
      else pictures.push(tile);
    }
  }
"""
    clips = """
const clips={expressions:'Front + 32°',release:'Laugh release · ¼×','isolated-52':'52 channels'};
if(DATA.neck.length)clips['accurig-mixamo']='27 actions';
tabs($('playback'),clips,clip,playback);"""
    changes = {
        "Facial benchmark": "MetaHuman MH.6 experiment",
        'href="README.md"': f'href="{doc}"',
        "Neck slip:": "Italics: main benchmark. Neck slip:",
        '<label>Detail <select': (
            '<a id="face-sheet" target="_blank" rel="noopener">Face comparison</a>\n'
            '<a id="eye-sheet" target="_blank" rel="noopener">Eyes + brows</a>\n'
            '<a id="mouth-sheet" target="_blank" rel="noopener">Mouth</a>\n'
            '<a id="ear-sheet" target="_blank" rel="noopener">Ears</a>\n'
            '<a id="blink-detail" target="_blank" rel="noopener">Blink close-ups</a>\n'
            '<a id="jaw-sheet" target="_blank" rel="noopener">Outlines</a>\n'
            '<label>Detail <select'
        ),
        "  $('frames').style.setProperty('--n',pictures.length);": (
            references + "  $('frames').style.setProperty('--n',pictures.length);"
        ),
        "Camera settings and native renders": "MetaHuman camera settings and native renders",
        "tabs($('playback'),{expressions:'Expressions',release:'Laugh release · ¼×'},clip,playback);": clips,
        "scrub.max=k==='expressions'?287:24;": "scrub.max={expressions:287,release:24,'isolated-52':1299,'accurig-mixamo':2045}[k];",
        "clip==='expressions'?'F'+String(index).padStart(3,'0')+' / 287':'Step '+index+' / 24'": "clip==='release'?'Step '+index+' / 24':'F'+String(index).padStart(3,'0')+' / '+scrub.max",
        "clip==='expressions'?1:4": "clip==='release'?4:1",
        "clip==='expressions'?24:6": "clip==='release'?6:24",
    }
    for original, replacement in changes.items():
        if original not in template:
            raise ValueError(f"OC viewer changed: {original}")
        template = template.replace(original, replacement)
    (dest / "index.html").write_text(template, encoding="utf-8", newline="\n")


def pose_sheets(dest, data, actor, records, *, verify=False):
    """Use identical views, annotations and column order for export and replay."""
    pictures = [r for r in data["comparison"]["pictures"] if r["actor"] == actor]
    by_method = {NAME: {r["cue"]: r for r in records}}
    for row in pictures:
        by_method.setdefault(row["method"], {})[row["cue"]] = row
    columns = [
        (markdown.TITLES[key], dest if key == NAME else BASE, by_method[key])
        for key in ("manual", NAME, "rodin") if key in by_method
    ]
    lines = {r["image"]: r["outline"] for r in pictures} | data["outlines"]
    ears = {r["image"]: r["ears"] for r in pictures} | data["ears"]
    folder = dest / "Media/images"
    comparison_sheets(folder, actor, data["cues"], columns, lines, ears, verify=verify)
    if "eyelids" in data:
        eyelid_sheet(folder, actor, data["cues"], columns, data["eyelids"], verify=verify)
    if "brows" in data:
        brow_sheet(folder, actor, data["cues"], columns, data["brows"],
                   uncovered=data.get("uncovered"), verify=verify)
    if not verify and "manual" in by_method:
        paired_regions(dest, actor, records, by_method["manual"], lines)
    return "manual" in by_method


def present(dest, data):
    source = data["source"]
    doc = (
        "README.md"
        if dest == ROOT / "experiments/metahuman"
        else data["repo"] + "experiments/metahuman/README.md"
    )
    viewer(dest, doc)
    overview(dest, data["actors"])
    base = data["repo"]
    comparison = data["comparison"]
    lines = [
        f"# MetaHuman transfer ({source['database']})",
        "",
        f"[Offline viewer](index.html) | [Method]({doc}) | [Scores](results/scores.csv) | "
        "[Response](results/response.csv) | [Continuity](results/temporal.csv) | "
        "[Head checks](results/readiness.csv)" + (" | [Neck](results/neck.csv)" if data["neck"] else ""),
        "",
        f"Local [UE {source['engine']} export](results/rig-source.json): {source['joints']} joints, "
        f"{source['raw_controls']} raw controls. [Rebuild locally]({doc}#reproduce) without a shared DNA file.",
        "",
        f"Development identities only. Comparison rows are read from the [PBR benchmark]({base}benchmark/RESULTS.md). "
        "They are not pooled with the experimental results.",
        "",
        *markdown.paper_header(neck_column=True),
    ]
    for actor in data["actors"]:
        for method in ("manual", NAME, "rodin"):
            source = data if method == NAME else comparison
            if not any(r["actor"] == actor and r["method"] == method for r in source["summary"]):
                continue
            prefix = "" if method == NAME else base + "benchmark/"
            cells = markdown._paper_row(source, actor, method, neck_column=True, prefix=prefix)
            if method == NAME:
                cells[0] = "**" + cells[0] + "**"
            lines.append("| " + " | ".join(cells) + " |")
    lines.extend(markdown.eye_details(data))
    lines.extend(
        [
            "",
            "Rigs cover 11 expressions. Static Rodin rows average only the available poses; unmeasured cells are blank. "
            "Contour is a symmetric distance between independent traces. Gain: driven minus frozen on nine "
            "common non-neutral expressions with one camera. Motion: P95 of 55 transition peaks "
            "at 192 Hz and maximum optical-flow residual over moving pairs at 24 fps. Neck: "
            "skinned P95 (rigid P95; coverage if partial), 27 actions. Compare only matching sectors.",
            "",
            "52 named inputs, with mouthClose conditional on an open jaw. A head check is not "
            "a deployment certification. The same studio and camera search are used for every method. "
            "Linear RGB gains are fitted once on 01 per rig, or separately for each static Rodin scan.",
        ]
    )
    for actor in data["actors"]:
        records = [r for r in data["scores"] if r["actor"] == actor]
        has_manual = pose_sheets(dest, data, actor, records)
        clips = [
            ("Front + quarter", "expressions"),
            ("Laugh release, 1/4 speed", "release"),
            ("52 input sweep", "isolated-52"),
        ]
        if data["neck"]:
            clips.append(("27 actions", "accurig-mixamo"))
        lines.extend(
            [
                "",
                f"## {actor.title()}",
                "",
                " | ".join(f"[{label}](Media/videos/{actor}-{name}.mp4)" for label, name in clips),
                "",
                *markdown.calibration_details(data, actor),
                f"[Face comparison](Media/images/{actor}-comparison.png) | "
                f"[Eyes + brows](Media/images/{actor}-eyes-comparison.png) | "
                f"[Mouth](Media/images/{actor}-mouth-comparison.png) | "
                f"[Ears](Media/images/{actor}-ears-comparison.png) | "
                f"[Lower-face outlines](Media/images/{actor}-contours-comparison.png)"
                + (f" | [Eye contours](Media/images/{actor}-eye-contours-comparison.png)" if "eyelids" in data else "")
                + (f" | [Brow contours](Media/images/{actor}-brow-contours-comparison.png)" if "brows" in data else ""),
                "",
                *(
                    [f"[Manual vs MetaHuman: all regional scores](Media/images/{actor}-regions.png)", ""]
                    if has_manual
                    else []
                ),
                f"[![Scored comparisons](Media/images/{actor}-comparison.png)](Media/images/{actor}-comparison.png)",
                "",
                f"[Blink close-ups](Media/images/{actor}-eyes.png) | "
                f"[Anatomy and relighting](Media/images/{actor}/{NAME}/readiness.png) | "
                f"[Channel audit](results/{actor}/{NAME}/channels.csv) | [Search](results/{actor}/{NAME}/candidates.csv)",
                "",
                "| Cue | Scored | Frame (0-based) | Yaw | Pitch | Native render |",
                "| --- | ---: | ---: | ---: | ---: | --- |",
            ]
        )
        for r in records:
            lines.append(
                f"| {r['cue']} | [{r['psnr']:.2f} dB]({r['image']}) | {r['frame']} | "
                f"{r['yaw']} | {r['pitch']} | [PNG]({r['render']}) |"
            )
    (dest / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
