"""GitHub-readable companion to the offline report, organized around the 5-axis paper taxonomy."""

from .protocol import NECK_SECTORS
from .video import TITLES


def _find(rows, **match):
    return next((r for r in rows if all(r.get(k) == v for k, v in match.items())), None)


def _paper_row(data, actor, method, *, neck_column):
    key = dict(actor=actor, method=method)
    static = method == "rodin"
    image = _find(data["summary"], **key, split="source5" if static else "all11")
    response = _find(data["response"], **key)
    motion = _find(data["temporal"], **key)
    head = _find(data["readiness"], **key)
    neck = _find(data.get("neck", []), **key, action="All")
    label = f"{actor.title()} · {TITLES[method]}"
    cells = [
        label + (" (static, 5)" if static else ""),
        f"{image['psnr']:.2f}",
        f"{image['lpips']:.3f}" if image["lpips"] is not None else "—",
        f"{image['nme'] * 100:.2f}" if image["nme"] is not None else "—",
        f"{response['gain_db']:+.2f}" if response else "—",
        f"{response['delta_nme'] * 100:.2f}" if response and response["delta_nme"] is not None else "—",
        f"{motion['residual_p95_mm']:.5f}" if motion else "—",
        f"{motion['warp_max']:.2f}" if motion else "—",
    ]
    if neck_column:
        if neck and neck["sectors"] < NECK_SECTORS:
            cells.append(f"[Partial {neck['sectors']}/{NECK_SECTORS}](results/{actor}/{method}/contact.csv)")
        else:
            cells.append(f"{neck['skinned_p95_mm']:.2f} ({neck['rigid_p95_mm']:.2f})" if neck else "—")
    cells.append(f"{head['gates_passed']:g}/5" if head else "—")
    return cells


def tables_md(data):
    experiment = data.get("suite") == "projected"
    base = data.get("repo", "../../" if experiment else "../")
    files = [
        ("Scores", "scores"),
        ("Subsets", "summary"),
        ("Response", "response"),
        ("Motion", "temporal"),
        ("Head checks", "readiness"),
        ("Neck", "neck"),
    ]
    headings = [
        "Actor / Method",
        "PSNR ↑ (dB)",
        "LPIPS ↓",
        "NME ↓ (%)",
        "Resp. Gain ↑ (dB)",
        "ΔNME ↓ (%)",
        "3D Residual ↓ (mm)",
        "2D Flicker ↓ (RGB)",
    ]
    if not experiment:
        headings.append("Neck Slip ↓ (mm)")
    headings.append("Head Checks")
    lines = [
        "# Projected controls experiment" if experiment else "# Benchmark evidence",
        "",
        "[Offline report](index.html) | [Protocol](README.md) | "
        + " | ".join(f"[{title} CSV](results/{name}.csv)" for title, name in files if data.get(name)),
        "",
        "## Paper summary" if experiment else "## Paper summary (5 axes)",
        "",
        (
            f"Projections reuse the neutral drawing. Italics show [PBR controls]({base}benchmark/RESULTS.md) "
            "for comparison only. High image scores do not imply a complete head."
            if experiment
            else "Appearance · Expression response · Motion continuity · Neck continuity · Head checks"
        ),
        "",
        "| " + " | ".join(headings) + " |",
        "| --- | " + "---: | " * (len(headings) - 2) + ":---: |",
    ]
    temporal = data["temporal"]
    readiness = data["readiness"]
    for actor, info in data["actors"].items():
        for method in info["methods"]:
            cells = _paper_row(data, actor, method, neck_column=not experiment)
            if method == "rodin":
                cells = [f"*{v}*" if v != "—" else v for v in cells]
            lines.append("| " + " | ".join(cells) + " |")
        if experiment:
            comparison = data["comparison"]
            for method in ("manual",):
                if _find(comparison["summary"], actor=actor, method=method, split="all11"):
                    cells = _paper_row(comparison, actor, method, neck_column=False)
                    lines.append("| " + " | ".join(f"*{v}*" for v in cells) + " |")

    lines.extend(
        [
            "",
            "PSNR is the mean of 11 best frame/view matches per rig, not the fixed-camera score used for "
            "response. 3D residual is the P95 of 55 transition peaks at 192 Hz. "
            + ("" if experiment or not data.get("neck") else "Neck slip includes the rigid control in parentheses. "
               "Incomplete rings show coverage only; see [diagnostics](results/neck.csv). ")
            + "Head checks do not certify engine readiness.",
            "",
            (
                "Each strip shows front, side, back, mouth, dark, left light and right light."
                if experiment
                else f"[Separate projected-controls experiment]({base}experiments/projected-controls/README.md)."
            ),
            "",
        ]
    )

    for actor, info in data["actors"].items():
        lines.extend(
            [
                f"## {actor.title()}",
                "",
                (
                    f"[Full-speed playback](Media/videos/{actor}-expressions.mp4) | "
                    f"[Quarter-speed laugh release](Media/videos/{actor}-release.mp4) | "
                    if info["animated"]
                    else ""
                )
                + f"[BS estimates](results/{actor}/ref/detected.csv)",
                "",
            ]
        )

        actor_ready = [r for r in readiness if r["actor"] == actor]
        if experiment:
            for r in actor_ready:
                method = TITLES[r["method"]]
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
            lines.extend([f"**{TITLES[method]}**: {links}", ""])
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
                    f"| {TITLES[method]} | " + " | ".join(checks) + f" | [7-panel strip]({r['strip']}) |"
                )
            lines.append("")
            for r in actor_ready:
                method = r["method"]
                lines.append(
                    f"- {TITLES[method]}: [measurements](results/{actor}/{method}/readiness.json) · "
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
                    f"| [{TITLES[r['method']]}](results/{actor}/{r['method']}/transitions.csv) "
                    f"| {r['supported_pairs']}/55 | {r['active']}/{r['total']} "
                    f"| {r['residual_pair']} · {r['residual_probe']} · {r['residual_sample']} |"
                )
            lines.append("")
            ablation = [r for r in motion if r.get("muted_epsilon_mm") is not None]
            historical = [r for r in data["archived"] if r["actor"] == actor]
            for r in ablation:
                lines.extend(
                    [
                        f"**{TITLES[r['method']]} threshold ablation.** At laugh weight 2/3 ± 0.00001, "
                        f"muting only the [laugh relief corrective](results/{actor}/{r['method']}/laugh-release.csv) "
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
                            f"| {TITLES[method]} | [{label}](results/{actor}/{method}/{table}.csv) | "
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
                "Exact inputs to Joint PSNR (zero-based frame index; open thumbnail for scored PNG or dB link for native Blender render).",
                "",
            ]
        )
        methods = info["methods"]
        lines.append("| Target | Reference | " + " | ".join(TITLES[m] for m in methods) + " |")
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
