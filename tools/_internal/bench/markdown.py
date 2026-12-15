"""GitHub-readable companion to the offline report, organized around the 5-axis paper taxonomy."""

from .video import TITLES


def _find(rows, **match):
    return next((r for r in rows if all(r.get(k) == v for k, v in match.items())), None)


def _ready_badge(row):
    if not row:
        return "—"
    label = f"{row['gates_passed']}/5"
    if "head only" in str(row.get("verdict", "")):
        return f"{label} *(head)*"
    return label


def tables_md(data):
    lines = [
        "# Benchmark evidence",
        "",
        "Open [the offline report](index.html) locally to inspect each selection. "
        "[Protocol & metric taxonomy](README.md) | [Scores CSV](results/scores.csv) | "
        "[Subsets CSV](results/summary.csv) | [Response CSV](results/response.csv) | "
        "[Motion CSV](results/temporal.csv) | [3D readiness CSV](results/readiness.csv) | "
        "[Neck CSV](results/neck.csv)",
        "",
        "## Paper summary (5 orthogonal axes)",
        "",
        "One unified table covering all five paper evaluation axes: "
        "**(1) Identity & Appearance** (`PSNR`, `LPIPS`, `NME` over all 11 poses; `source5` for static scans), "
        "**(2) Expression Response** (`Gain` vs frozen neutral & `ΔNME` on 9 shared non-neutral poses), "
        "**(3) Motion Continuity** (`3D Jump` across threshold ε & `2D Flicker` peak compensated RGB residual), "
        "**(4) Neck Continuity** (`Neck Slip` P95 mm across 27 motions, with rigid control in parentheses), and "
        "**(5) 3D Asset Readiness** (5 binary hard gates). "
        "Auxiliary diagnostics (`SSIM`, lid/lip apertures, 24/192 Hz step convergence, jerk, per-motion neck) remain archived and verified in `results/*.csv`.",
        "",
        "| Actor / Method | PSNR ↑ (dB) | LPIPS ↓ | NME ↓ (%) | Resp. Gain ↑ (dB) | ΔNME ↓ (%) | 3D Jump ↓ (mm) | 2D Flicker ↓ (RGB) | Neck Slip ↓ (mm) | 3D Ready |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |",
    ]
    summary = data["summary"]
    response = data["response"]
    temporal = data["temporal"]
    readiness = data.get("readiness", [])
    neck = data.get("neck", [])

    for actor, info in data["actors"].items():
        actor_title = actor.title()
        for method in info["methods"]:
            split = "source5" if method == "rodin" else "all11"
            s = _find(summary, actor=actor, method=method, split=split)
            if not s:
                continue
            resp = _find(response, actor=actor, method=method)
            temp = _find(temporal, actor=actor, method=method)
            rdy = _find(readiness, actor=actor, method=method)
            nk = _find(neck, actor=actor, method=method, action="All")

            name = f"{actor_title} · {TITLES[method]}"
            if method == "rodin":
                name = f"*{name} (static, 5)*"
            psnr_str = f"{s['psnr']:.2f}"
            lpips_str = f"{s['lpips']:.3f}" if s.get("lpips") not in (None, "") else "—"
            nme_str = f"{s['nme'] * 100:.2f}" if s.get("nme") not in (None, "") else "—"
            gain_str = f"{resp['gain_db']:+.2f}" if resp else "—"
            dnme_str = (
                f"{resp['delta_nme'] * 100:.2f}"
                if resp and resp.get("delta_nme") is not None
                else "—"
            )
            jump_str = f"{temp['epsilon_mm']:.4f}" if temp else "—"
            flicker_str = f"{temp['warp_max']:.2f}" if temp else "—"
            neck_str = (
                f"{nk['skinned_p95_mm']:.2f} *({nk['rigid_p95_mm']:.2f})*"
                if nk
                else "—"
            )
            ready_str = _ready_badge(rdy)
            if method == "rodin":
                psnr_str, lpips_str, nme_str = f"*{psnr_str}*", f"*{lpips_str}*", f"*{nme_str}*"
            lines.append(
                f"| {name} | {psnr_str} | {lpips_str} | {nme_str} | {gain_str} | {dnme_str} | "
                f"{jump_str} | {flicker_str} | {neck_str} | {ready_str} |"
            )

    lines.extend(
        [
            "",
            "> [!NOTE]",
            "> Joint PSNR uses one bounded frame and camera search per pose (best match, not blind prediction). "
            "Response, continuity, and readiness use fixed framing. Compare each rig's `Neck Slip` against its own rigid control in parentheses. "
            "See [projected controls](../experiments/projected-controls/README.md)."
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

        # Compact source list
        src_parts = []
        for method in info["methods"]:
            links = ", ".join(f"[{p.split('/')[-1]}](../{p})" for p in info["sources"][method])
            src_parts.append(f"**{TITLES[method]}**: {links}")
        lines.append("Sources — " + " · ".join(src_parts) + ".")
        lines.append("")

        # Compact 5-gate 3D readiness breakdown (1 representative metric per gate)
        actor_ready = [r for r in readiness if r["actor"] == actor]
        if actor_ready:
            lines.extend(
                [
                    "### 3D asset readiness (5 hard gates)",
                    "",
                    "| Method | Closure (Back %) ↑ | UV (P95) ↓ | Oral (% / Stretch ↓) | Parts (T / E / Tg mm) | Relight (Dark ↓ / L-R ↑) | Verdict | Proof |",
                    "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
                ]
            )
            for r in actor_ready:
                lines.append(
                    f"| {TITLES[r['method']]} | {r['back_frontface_pct']:.1f}% | "
                    f"{r['uv_anisotropy_p95']:.2f} | "
                    f"{r['oral_cavity_pct']:.1f}% / {r['mouth_stretch_p99']:.1f}× | "
                    f"{r['teeth_move_mm']:.1f} / {r['eye_move_mm']:.1f} / {r['tongue_move_mm']:.1f} | "
                    f"{r['dark_luma']:.1f} / {r['relight_lr_rms']:.1f} | "
                    f"{r['verdict']} | [7-panel strip]({r['strip']}) |"
                )
            lines.append("")

        # Collapsible continuity diagnostics (stress test + peak residual frames)
        ablation = [r for r in temporal if r["actor"] == actor and r.get("muted_epsilon_mm") is not None]
        historical = [r for r in data["archived"] if r["actor"] == actor]
        if ablation or historical:
            lines.extend(
                [
                    "<details><summary>Continuity diagnostics: threshold stress test &amp; peak transition pairs</summary>",
                    "",
                ]
            )
            for r in ablation:
                lines.extend(
                    [
                        f"**{TITLES[r['method']]} threshold ablation.** At laugh weight 2/3 ± 0.00001, "
                        f"muting only the [laugh relief corrective](results/{actor}/{r['method']}/laugh-release.csv) "
                        f"reduces the 3D jump from `{r['epsilon_mm']:.5f}` to `{r['muted_epsilon_mm']:.5f} mm` "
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
                "### Selected frames",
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

    return "\n".join(lines)
