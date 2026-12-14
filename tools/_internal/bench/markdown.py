"""GitHub-readable companion to the offline report."""

from .video import TITLES


def tables_md(data):
    lines = [
        "# Benchmark evidence",
        "",
        "Open [the offline report](index.html) locally to inspect each selection. "
        "[Protocol](README.md) | [Every selected image and camera](results/scores.csv) | "
        "[Subset scores](results/summary.csv) | [Motion](results/temporal.csv) | "
        "[3D readiness](results/readiness.csv)",
        "",
        "Joint PSNR = one bounded frame and camera search per pose, averaged in dB. "
        "It measures a best match, not a blind prediction. Video and response checks use fixed framing. "
        "Rodin scans use independent geometry and are shown only as still references.",
        "",
    ]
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
                "| Method | Poses | Joint PSNR (dB) | Source |",
                "| --- | ---: | ---: | --- |",
            ]
        )
        for method in info["methods"]:
            split = "source5" if method == "rodin" else "all11"
            row = next(
                r
                for r in data["summary"]
                if r["actor"] == actor and r["method"] == method and r["split"] == split
            )
            source = "<br>".join(f"[{p.split('/')[-1]}](../{p})" for p in info["sources"][method])
            name = TITLES[method]
            if method == "rodin":
                lines.extend(
                    ["", f"**{name} (static only):** {row['psnr']:.2f} dB on 5 distinct scans.", "", source]
                )
            else:
                lines.append(f"| {name} | {row['count']} | {row['psnr']:.2f} | {source} |")
        lines.extend(
            [
                "",
                "### Driven vs frozen",
                "",
                "Fixed camera on the [nine shared non-neutral poses](results/response-poses.csv) (02-09, 11). "
                "Positive gain means the driven expression beats the same rig held at neutral. "
                "Movement errors compare 29 landmark displacements from neutral, in fractions of outer-eye span.",
                "",
                "| Method | Gain dB | Improved | Movement error | Frozen error | Detected |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for r in data["response"]:
            if r["actor"] == actor:
                err = "n/a" if r["delta_nme"] is None else f"{r['delta_nme']:.2%}"
                still = "n/a" if r["frozen_nme"] is None else f"{r['frozen_nme']:.2%}"
                lines.append(
                    f"| {TITLES[r['method']]} | {r['gain_db']:+.2f} | {r['improved']}/{r['count']} | "
                    f"{err} | {still} | {r['detected']}/{r['count']} |"
                )
        lines.extend(
            [
                "",
                "### Motion continuity",
                "",
                "| Method | Active probes | Peak step 24 / 192 Hz (mm) | Threshold jump (mm) | Worst frame |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for r in data["temporal"]:
            if r["actor"] == actor:
                lines.append(
                    f"| {TITLES[r['method']]} | {r['active']}/{r['total']} | "
                    f"{r['left24_mm']:.3f} / {r['left192_mm']:.3f} | "
                    f"{r['epsilon_mm']:.5f} | {r['worst_frame']} |"
                )
        for r in data["temporal"]:
            if r["actor"] == actor and r["muted_epsilon_mm"] is not None:
                lines.extend(
                    [
                        "",
                        f"**{TITLES[r['method']]} stress test.** At laugh weight 2/3 +/- 0.00001, "
                        f"muting only the [laugh relief corrective](results/{actor}/{r['method']}/laugh-release.csv) "
                        f"changes the jump from {r['epsilon_mm']:.5f} to {r['muted_epsilon_mm']:.5f} mm. "
                        "This ablation is not used for any scored image.",
                    ]
                )
        lines.extend(
            [
                "",
                "Peak and jump use the left smile probe during laugh release. "
                "Worst frame uses motion-compensated RGB residual on the full controlled sequence.",
                "",
            ]
        )
        readiness = [r for r in data.get("readiness", []) if r["actor"] == actor]
        if readiness:
            lines.extend(
                [
                    "### 3D asset readiness",
                    "",
                    "Objective five-gate check for game-ready 3D character assets: 3D back-head closure, conformal UV unwrap, "
                    "split-lip oral cavity, articulated teeth/eyes, and relightable PBR skin. "
                    "See [projected controls](../experiments/projected-controls/README.md)."
                    "",
                    "| Method | Depth (mm) | Back % | UV P95 | Oral % | Stretch P99 | Teeth / Eye / Tongue (mm) | Dark | L-R RMS | Verdict | Proof |",
                    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
                ]
            )
            for r in readiness:
                lines.append(
                    f"| {TITLES[r['method']]} | {r['head_depth_mm']:.1f} | {r['back_frontface_pct']:.1f}% | "
                    f"{r['uv_anisotropy_p95']:.2f} | {r['oral_cavity_pct']:.1f}% | {r['mouth_stretch_p99']:.2f}x | "
                    f"{r['teeth_move_mm']:.1f} / {r['eye_move_mm']:.1f} / {r['tongue_move_mm']:.1f} | "
                    f"{r['dark_luma']:.1f} | {r['relight_lr_rms']:.1f} | {r['verdict']} | "
                    f"[7-panel strip]({r['strip']}) |"
                )
            lines.append("")
        historical = [r for r in data["archived"] if r["actor"] == actor]
        if historical:
            lines.extend(
                [
                    "<details><summary>Peak transitions: original edits and controlled rerenders</summary>",
                    "",
                    "Peaks were detected separately in each clip. Original edits have different timing, "
                    "framing and lighting; do not treat their [residuals](results/archived.csv) as a matched ranking.",
                    "",
                    "| Method | Clip | Pair | Peak RGB | Before | After |",
                    "| --- | --- | --- | ---: | --- | --- |",
                ]
            )
            for record in historical:
                method = record["method"]
                current = next(r for r in data["temporal"] if r["actor"] == actor and r["method"] == method)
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
                "### Selected frames",
                "",
                "These are the exact inputs to PSNR after the joint search. "
                "Open a thumbnail for the scored PNG or the dB link for the native Blender frame. "
                "The frame numbers are zero-based. Blank entries have no corresponding scan.",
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
                row = next(
                    (
                        r
                        for r in data["scores"]
                        if r["actor"] == actor and r["method"] == method and r["cue"] == cue
                    ),
                    None,
                )
                if not row:
                    cells.append("")
                    continue
                frame = "" if row["frame"] is None else f" F{row['frame']}"
                name = row["image"]
                cells.append(f"[![{method}]({name})]({name}) [{row['psnr']:.2f} dB{frame}]({row['render']})")
            lines.append("| " + " | ".join(cells) + " |")
        lines.append("")
    if data["neck"]:
        lines.extend(
            [
                "## Neck motion",
                "",
                "[Per-motion evidence](results/neck.csv)",
                "",
                "| Assembly | Frames | Skin slip (mm) | Rigid control (mm) |",
                "| --- | ---: | ---: | ---: |",
            ]
        )
        for r in data["neck"]:
            if r["action"] == "All":
                lines.append(
                    f"| {TITLES[r['method']]} | {r['frames']} | "
                    f"{r['skinned_p95_mm']:.2f} | {r['rigid_p95_mm']:.2f} |"
                )
        lines.extend(
            [
                "",
                "95th percentile over frame-level spatial P95 slip. "
                "Different rigs: compare each row with its own rigid control.",
                "",
            ]
        )
    return "\n".join(lines)
