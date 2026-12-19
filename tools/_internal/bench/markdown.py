"""GitHub-readable companion to the offline report, organized around the 5-axis paper taxonomy."""

from . import roster
from .photometry import CHANNELS
from .protocol import NECK_SECTORS, stem
from .video import TITLES


def _find(rows, **match):
    return next((r for r in rows if all(r.get(k) == v for k, v in match.items())), None)


def _paper_row(data, actor, method, *, neck_column, prefix=""):
    key = dict(actor=actor, method=method)
    static = method == "rodin"
    image = _find(data["summary"], **key, split="all11")
    response = _find(data["response"], **key)
    motion = _find(data["temporal"], **key)
    head = _find(data["readiness"], **key)
    neck = _find(data.get("neck", []), **key, action="All")
    label = f"{actor.title()} · {data.get('names', TITLES)[method]}"
    cells = [
        label + (f" (static, {image['count']}/11)" if static else ""),
        f"{image['psnr']:.2f}",
        f"{image['eyes_psnr']:.2f}",
        f"{image['mouth_psnr']:.2f}",
        f"{image['ears_psnr']:.2f}" if image["ears_psnr"] is not None else "n/a",
        f"{image['contour_px']:.2f}" if image["contour_px"] is not None else "—",
        *(
            f"{image[k]:.4f}" if image[k] is not None else "—"
            for k in ("ssim", "eyes_ssim", "mouth_ssim", "ears_ssim", "lpips", "eyes_lpips", "mouth_lpips", "ears_lpips")
        ),
        f"{image['nme'] * 100:.2f}" if image["nme"] is not None else "—",
    ]
    if static:
        return cells + [""] * (6 if neck_column else 5)
    cells += [
        f"{response['gain_db']:+.2f}" if response else "—",
        f"{response['delta_nme'] * 100:.2f}" if response and response["delta_nme"] is not None else "—",
        f"{motion['residual_p95_mm']:.5f}" if motion else "—",
        f"{motion['warp_max']:.2f}" if motion else "—",
    ]
    if neck_column:
        coverage = ""
        if neck and neck["sectors"] < NECK_SECTORS:
            coverage = f"; [{neck['sectors']}/{NECK_SECTORS}]({prefix}results/{actor}/{method}/contact.csv)"
        cells.append(f"{neck['skinned_p95_mm']:.2f} ({neck['rigid_p95_mm']:.2f}{coverage})" if neck else "—")
    cells.append(f"{head['gates_passed']:g}/5" if head else "—")
    return cells


def paper_header(*, neck_column):
    headings = [
        "Actor / Method",
        "Face PSNR ↑ (dB)",
        "Eyes + brows ↑ (dB)",
        "Mouth PSNR ↑ (dB)",
        "Ears PSNR ↑ (dB)",
        "Contour ↓ (px)",
        "Face SSIM ↑",
        "Eyes + brows SSIM ↑",
        "Mouth SSIM ↑",
        "Ears SSIM ↑",
        "Face LPIPS ↓",
        "Eyes + brows LPIPS ↓",
        "Mouth LPIPS ↓",
        "Ears LPIPS ↓",
        "NME ↓ (%)",
        "Resp. Gain ↑ (dB)",
        "ΔNME ↓ (%)",
        "3D Residual ↓ (mm)",
        "2D Flicker ↓ (RGB)",
    ]
    if neck_column:
        headings.append("Neck Slip ↓ (mm)")
    headings.append("Head Checks")
    return [
        "| " + " | ".join(headings) + " |",
        "| --- | " + "---: | " * (len(headings) - 2) + ":---: |",
    ]


def calibration_details(data, actor, *, sheet=False):
    lines = [
        "<details><summary>Color calibration and matched raw scores</summary>",
        "",
        "After shared lighting, fit linear RGB gains once per rig (01) or per independent static GLB "
        "(its own reference). The front render is the fit input. Raw and balanced scores below use "
        "the same selected camera for that pose, not necessarily the frontal camera.",
        "",
        "| Asset | Color fit render | R | G | B | Raw (dB) | Balanced (dB) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in data["scores"]:
        if row["actor"] != actor or (row["mode"] != "scan" and not row["cue"].startswith("01")):
            continue
        method = row["method"]
        name = stem(row["first"] if row["mode"] == "scan" else 0, (0, 0))
        native = f"Media/images/{actor}/{method}/native/{name}.png"
        gains = " | ".join(f"{row[k]:.3f}" for k in CHANNELS)
        lines.append(
            f"| {data['names'][method]} | [{row['cue']}]({native}) | {gains} | "
            f"{row['raw_psnr']:.2f} | {row['psnr']:.2f} |"
        )
    if sheet:
        lines.extend(["", f"[Raw and balanced images](Media/images/{actor}-calibration.webp)"])
    return lines + ["", "</details>", ""]


EYE_NOTE = (
    "Eye contour: symmetric point-to-curve error on the same 384 px views, averaged over both eyes' "
    "upper and lower margins and visible folds. Where a crease merges or is indistinct its curve "
    "follows that image's upper margin. Tinted bands show the separation. No eye-only realignment."
)


def eye_details(data):
    summaries = data["summary"] + data.get("numbers", {}).get("summary", [])
    rows = [r for r in summaries if r["split"] == "all11" and "apex_count" in r]
    if not rows:
        return []
    lines = [
        "", "<details><summary>Eyes + brows and ears: catchlights, contours, peaks and lower-lid rolls</summary>", "",
        EYE_NOTE, "",
        "Catchlight match: same visibility (on/on or off/off) per measurable eye. Closed reference eyes "
        "and unresolved pairs are excluded. A render-only blink is a miss. Position and brightness "
        "are not scored. Per-eye decisions in scores.csv are drawing/render.", "",
        "Brow contour uses visible upper and lower edges. Roll contour follows the groove below "
        "the lower lid (aegyo-sal), separately from eye contour. Lower lid low excludes 15% of the "
        "span at each corner before fitting. All distances are in pixels. "
        "Point cells show mean absolute ΔX / ΔY, capped per axis at half the reference eye width or visible ear height. "
        "A missing render point costs that cap on both axes. Below: uncapped error on matched pairs "
        "only, matches / reference points and misses. A missing reference point is not scored.", "",
        "Ear contour: symmetric outer-rim error per visible reference ear, capped at half its visible "
        "height. Ear low: bottom of the visible arc, centred across the contiguous 0.5 px plateau. "
        "An undetected render rim costs the cap. Parentheses: matched / visible reference ears.", "",
        "| Actor / Method | Catchlight match ↑ | Eye contour ↓ | Brow contour ↓ | Roll contour ↓ | Ear contour ↓ (px) | Ear low ↓ | Brow peak ↓ | Upper lid peak ↓ | Lower lid low ↓ | Roll low ↓ |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        label = f"{r['actor'].title()} · {data['names'][r['method']]}"
        match = f"{r['glint_matches']}/{r['glint_count']}" if r.get("glint_count") else "n/a"
        values = [f"{r[k]:.2f}" if r.get(k) is not None else "n/a" for k in ("eye_contour_px", "brow_contour_px")]
        count = r.get("roll_count", 0)
        roll = f"{r['roll_contour_px']:.2f}" if count else "n/a"
        values.append(f"{roll} ({count}/{2 * r['count']})")
        ears = r.get("ear_ref_count", 0)
        cost = " · penalty only" if not r.get("ear_count") else ""
        values.append(f"{r['ear_contour_px']:.2f} ({r['ear_count']}/{ears}{cost})" if ears else "n/a")
        for field in ("ear_low", "brow_peak", "apex", "lid_low", "roll_low"):
            total = r.get(field + "_ref_count", 0)
            if not total:
                values.append("n/a")
                continue
            count = r[field + "_count"]
            capped = f"{r[field + '_capped_x_px']:.2f} / {r[field + '_capped_y_px']:.2f}"
            raw = f"{r[field + '_x_px']:.2f} / {r[field + '_y_px']:.2f}" if count else "n/a"
            values.append(f"{capped}<br>Matched: {raw}<br>{count}/{total} · Miss: {total - count}")
        lines.append(f"| {label} | {match} | " + " | ".join(values) + " |")
    return [*lines, "", "</details>"]


def tables_md(data):
    humanoit = data.get("suite") == "humanoit"
    experiment = humanoit or data.get("suite") == "projected"
    base = data.get("repo", "../../" if experiment else "../")
    data = roster.view(data)
    eyes = "eyelids" in data
    names = data["names"]
    combined = data["suite"] == "benchmark" and "comparison" in data
    tables = "results/comparison" if combined else "results"
    files = [
        ("Scores", "scores"),
        ("Subsets", "summary"),
        ("Response", "response"),
        ("Motion", "temporal"),
        ("Head checks", "readiness"),
        ("Neck", "neck"),
    ]
    lines = [
        "# Humanoit: portrait vs scan" if humanoit else "# Projected controls experiment" if experiment else "# Benchmark evidence",
        "",
        "[Offline report](index.html) | [Protocol](README.md) | "
        + " | ".join(f"[{title} CSV]({tables}/{name}.csv)" for title, name in files if data.get(name)),
        "",
        "## Paper summary" if experiment else "## Paper summary (5 axes)",
        "",
        (
            "Humanoit 2D fits the original 01 drawing. Humanoit 3D fits the face surface of one neutral Rodin bust. "
            "Hair Studio uses SAFE-Hair for 2D and Follow mesh on an automatically separated wig for 3D. "
            f"Italics show [existing rigs]({base}benchmark/RESULTS.md) for context, not matched supervision."
            if humanoit else
            f"Projections reuse the neutral drawing. Italics show [PBR controls]({base}benchmark/RESULTS.md) "
            "for comparison only. High image scores do not imply a complete head."
            if experiment
            else "Image metrics use the same full-face selections. Rigs cover all 11 expressions; "
            "Rodin averages only the available stills (count shown). Blank cells are unmeasured. "
            "Contour is the symmetric distance between independently traced lower faces on the 384 px crop."
        ),
        "",
        *paper_header(neck_column=not experiment),
    ]
    temporal = data["temporal"]
    readiness = data["readiness"]
    numbers = data.get("numbers", {})
    for actor, info in data["actors"].items():
        reports = info.get("reports", {})
        methods = list(info["methods"])
        for row in numbers.get("readiness", []):
            if row["actor"] == actor:
                methods.insert(next((i for i,m in enumerate(methods) if m in ("humanoit-3d", "rodin")), len(methods)),
                               row["method"])
        for method in methods:
            prefix = base + reports[method] if method in reports else ""
            numeric = method not in info["methods"]
            cells = _paper_row(numbers if numeric else data, actor, method, neck_column=not experiment, prefix=prefix)
            if numeric:
                cells[0] += " (numbers only)"
            if prefix:
                cells[0] = f"[{cells[0]}]({prefix}RESULTS.md#{actor})"
            lines.append("| " + " | ".join(cells) + " |")
        if experiment:
            comparison = data["comparison"]
            for method in ("manual", "metahuman"):
                if _find(comparison["summary"], actor=actor, method=method, split="all11"):
                    cells = _paper_row(comparison, actor, method, neck_column=False)
                    lines.append("| " + " | ".join(f"*{v}*" for v in cells) + " |")
    if numbers:
        source = f"{base}experiments/humanoit/" if combined else ""
        portraits = " / ".join(
            f"[{actor.title()}]({base}{path})" for actor, files in data["portrait_inputs"].items()
            for path in files if path.endswith(".png")
        )
        lines.extend(["", f"Humanoit 2D inputs (original 01 crops): {portraits}. "
                      "SAFE-Hair is a research-only comparison. Its media stay local. "
                      f"[Portrait scores]({source}results/portrait/scores.csv) | "
                      f"[Checks]({source}results/portrait/readiness.csv) | "
                      f"[Method and attribution]({source}README.md#portrait-hair)"])
    lines.extend(eye_details(data))
    if combined:
        lines.extend(["", "All published animated rigs passing **5/5** head checks for that character are shown. "
                      "Linked rows open the originating experiment. Static scans are reference only."])
        links = [
            f"{a.title()} [faces](Media/images/{a}-comparison.webp) / [eyes + brows](Media/images/{a}-eyes-comparison.webp)"
            f" / [mouth](Media/images/{a}-mouth-comparison.webp)"
            f" / [ears](Media/images/{a}-ears-comparison.webp)"
            f" / [outlines](Media/images/{a}-contours-comparison.webp)"
            + (f" / [eye contours](Media/images/{a}-eye-contours-comparison.webp)" if eyes else "")
            + (f" / [brow contours](Media/images/{a}-brow-contours-comparison.webp)" if "brows" in data else "")
            for a, info in data["actors"].items() if info["animated"]
        ]
        if links:
            lines.extend(["", "**All 11 expressions:** " + " | ".join(links)])

    lines.extend(
        [
            "",
            "Color gains are locked per rig (01) or per independent Rodin GLB (its own target). "
            "Static fits are in-sample references, not animated results. "
            "PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for "
            "response. 3D residual is the P95 of 55 transition peaks at 192 Hz. "
            + ("" if experiment or not data.get("neck") else "Neck slip: skinned P95 (rigid P95; coverage if partial). "
               f"Only observed sectors count. Compare [measurements]({tables}/neck.csv) on matching sectors. ")
            + "Head checks do not certify engine readiness.",
            "",
            (
                "Each strip shows front, side, back, mouth, dark, left light and right light."
                if experiment
                else f"[Humanoit 2D and 3D]({base}experiments/humanoit/RESULTS.md) | "
                f"[Projected controls]({base}experiments/projected-controls/RESULTS.md)"
            ),
            "",
        ]
    )

    for actor, info in data["actors"].items():
        videos = "Media/videos/" + info.get("video_dir", "")
        reports = info.get("reports", {})
        folders = {m: base + reports[m] if m in reports else "" for m in info["methods"]}
        lines.extend(
            [
                f"## {actor.title()}",
                "",
                (
                    f"[Full-speed playback]({videos}{actor}-expressions.mp4) | "
                    f"[Quarter-speed laugh release]({videos}{actor}-release.mp4) | "
                    if info["animated"]
                    else ""
                )
                + f"[BS estimates](results/{actor}/ref/detected.csv)",
                "",
            ]
        )

        lines.extend(calibration_details(data, actor, sheet=combined or humanoit))
        plates = f"{base}benchmark/Media/images" if info.get("shared_plates") else "Media/images"
        if humanoit:
            note = ("The 3D fit passed all five checks and shares the main comparison."
                    if info.get("shared_plates") else
                    "Plates include fits before the 5/5 filter. Fractions are passed head checks.")
            lines.extend([f"{note} [Brow contours and hair-hidden checks]({plates}/{actor}-brow-contours-comparison.webp)", ""])
        if (combined or humanoit) and info["animated"]:
            face = f"{plates}/{actor}-comparison.webp"
            lines.extend([
                f"[![{actor.title()} reference, animated rigs and available static scans]({face})]({face})",
                "",
                f"[Eyes + brows]({plates}/{actor}-eyes-comparison.webp) | "
                f"[Mouth]({plates}/{actor}-mouth-comparison.webp) | "
                f"[Ears]({plates}/{actor}-ears-comparison.webp) | "
                f"[Lower-face outlines]({plates}/{actor}-contours-comparison.webp)",
                "",
            ])
        actor_ready = [r for r in readiness if r["actor"] == actor]
        if experiment:
            for r in actor_ready:
                method = names[r["method"]]
                failed = f" · {r['failed_gates']}" if r["failed_gates"] else ""
                lines.extend(
                    [
                        f"**{method}** · {r['verdict']}{failed}",
                        "",
                        f"[![{actor.title()} {method} diagnostic strip]({r['strip']})]({r['strip']})",
                        "",
                    ]
                )

        lines.extend(["<details><summary>Sources and head checks</summary>", ""])
        for method in info["methods"]:
            links = ", ".join(f"[{p.split('/')[-1]}]({base}{p})" for p in info["sources"][method])
            if method in reports:
                links = f"[Experiment]({folders[method]}RESULTS.md#{actor}), " + links
            lines.extend([f"**{names[method]}**: {links}", ""])
        if actor_ready:
            lines.extend(
                [
                    "| Method | Closure | UV | Mouth | Teeth & eyes | Light | Evidence |",
                    "| --- | --- | --- | --- | --- | --- | --- |",
                ]
            )
            for r in actor_ready:
                method = r["method"]
                checks = [
                    "Pass" if r[f"gate_{k}"] else "**Fail**"
                    for k in ("closure", "uv", "oral", "parts", "relight")
                ]
                lines.append(
                    f"| {names[method]} | " + " | ".join(checks) + f" | [7-panel strip]({r['strip']}) |"
                )
            for r in numbers.get("readiness", []):
                if r["actor"] == actor:
                    checks = ["Pass" if r["gate_" + k] else "**Fail**" for k in ("closure", "uv", "oral", "parts", "relight")]
                    lines.append(f"| {names[r['method']]} | " + " | ".join(checks)
                                 + f" | [Checks CSV]({source}results/portrait/readiness.csv) |")
            lines.extend([
                "",
                "UV checks use neutral surface area (P95 ≤ 3.5, smear ≤ 15%). "
                "The original triangle-count figures are for comparison only.",
                "",
                "| Method | UV P95 by area | Smear by area | P95 by count | Smear by count |",
                "| --- | ---: | ---: | ---: | ---: |",
            ])
            for r in [*actor_ready, *numbers.get("readiness", [])]:
                if r["actor"] == actor:
                    lines.append(
                        f"| {names[r['method']]} | {r['uv_area_p95']:.4f} | {r['uv_area_smear_pct']:.2f}% "
                        f"| {r['uv_anisotropy_p95']:.4f} | {r['uv_smear_pct']:.2f}% |"
                    )
            lines.append("")
            for r in actor_ready:
                method = r["method"]
                if "uv_unit_square_p95" in r:
                    lines.append(
                        f"- {names[method]}: UV P95 by triangle count {r['uv_anisotropy_p95']:.4f} in "
                        f"{r['uv_width']} x {r['uv_height']} texel space "
                        f"({r['uv_unit_square_p95']:.4f} assuming a square). "
                        f"[Fit receipt]({folders[method]}results/{actor}/{method}/origin.json)"
                    )
                lines.append(
                    f"- {names[method]}: [measurements]({folders[method]}results/{actor}/{method}/readiness.json) · "
                    f"[mouth probe](Media/images/{actor}/{method}/mouth-probe.png) · "
                    f"[lighting mask](Media/images/{actor}/{method}/face-mask.png)"
                )
                if not r["oral_samples"]:
                    lines.append("  No measurable 36 mm aperture in the frontal laugh render.")
                elif (
                    r["oral_overlay_hits"] == r["oral_samples"]
                    and r["oral_jaw_delta_mm"] == 0
                    and r["oral_tongue_delta_mm"] in (0, None)
                ):
                    lines.append(
                        f"  An overlay covers all {r['oral_samples']} samples. {r['oral_cavity_pct']:.2f}% reach "
                        "the 8 mm recess; none hits a separate tooth. At peak laugh the available jaw and "
                        "tongue probes give zero median change in visible depth. The checks do not certify "
                        "visible articulation."
                    )
        lines.extend(["", "</details>", ""])

        motion = [r for r in temporal if r["actor"] == actor]
        if motion:
            lines.extend(
                [
                    "<details><summary>Continuity diagnostics and transition coverage</summary>",
                    "",
                    "| Method | Supported pairs | Active probes | Worst pair · Probe · Sample (192 Hz) |",
                    "| --- | ---: | ---: | --- |",
                ]
            )
            for r in motion:
                lines.append(
                    f"| [{names[r['method']]}]({folders[r['method']]}results/{actor}/{r['method']}/transitions.csv) "
                    f"| {r['supported_pairs']}/55 | {r['active']}/{r['total']} "
                    f"| {r['residual_pair']} · {r['residual_probe']} · {r['residual_sample']} |"
                )
            for r in numbers.get("temporal", []):
                if r["actor"] == actor:
                    lines.append(
                        f"| [{names[r['method']]}]({source}results/portrait/temporal.csv) "
                        f"| {r['supported_pairs']}/55 | {r['active']}/{r['total']} "
                        f"| {r['residual_pair']} · {r['residual_probe']} · {r['residual_sample']} |"
                    )
            lines.append("")
            ablation = [r for r in motion if r.get("muted_epsilon_mm") is not None]
            historical = [r for r in data["archived"] if r["actor"] == actor]
            for r in ablation:
                lines.extend(
                    [
                        f"**{names[r['method']]} threshold ablation.** At laugh weight 2/3 ± 0.00001, "
                        f"muting only the [laugh relief corrective]({folders[r['method']]}results/{actor}/{r['method']}/laugh-release.csv) "
                        f"changes the left smile threshold step from `{r['epsilon_mm']:.5f}` to `{r['muted_epsilon_mm']:.5f} mm` "
                        "(not used for any scored image).",
                        "",
                    ]
                )
            if historical:
                lines.extend(
                    [
                        "Peaks were detected separately in each clip. Original edits have different timing, "
                        "framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.",
                        "",
                        "| Method | Clip | Pair | Peak RGB | Before | After |",
                        "| --- | --- | --- | ---: | --- | --- |",
                    ]
                )
                for record in historical:
                    method = record["method"]
                    current = _find(temporal, actor=actor, method=method)
                    for r, label, suffix, table in [
                        (record, "Original MP4", "edit", "mp4-residual"),
                        (current, "Controlled", "residual", "render-residual"),
                    ]:
                        folder = f"Media/images/{actor}/{method}/{suffix}"
                        frame = r["worst_frame"]
                        lines.append(
                            f"| {names[method]} | [{label}]({folders[method]}results/{actor}/{method}/{table}.csv) | "
                            f"F{frame - 1} to F{frame} | {r['warp_max']:.3f} | "
                            f"![Before]({folder}-before.png) | ![After]({folder}-after.png) |"
                        )
            lines.extend(["", "</details>", ""])

        lines.extend(
            [
                "<details><summary>Selected frames and native renders</summary>"
                if experiment
                else "### Selected frames",
                "",
                "Exact inputs to Joint PSNR (zero-based frame index; thumbnail: balanced PNG; dB link: uncorrected native render).",
                "",
            ]
        )
        methods = info["methods"]
        lines.append("| Target | Reference | " + " | ".join(names[m] for m in methods) + " |")
        lines.append("| --- | --- | " + " --- |" * len(methods))
        for i, cue in enumerate(data["cues"], 1):
            ref = f"Media/images/{actor}/ref/{i:02d}.png"
            cells = [cue, f"[![{cue}]({ref})]({ref})"]
            for method in methods:
                row = _find(data["scores"], actor=actor, method=method, cue=cue)
                if not row:
                    cells.append("")
                    continue
                frame = "" if row["frame"] is None else f" F{row['frame']}"
                name = row["image"]
                cells.append(f"[![{method}]({name})]({name}) [{row['psnr']:.2f} dB{frame}]({row['render']})")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
        if experiment:
            lines.extend(["</details>", ""])

    return "\n".join(lines)
