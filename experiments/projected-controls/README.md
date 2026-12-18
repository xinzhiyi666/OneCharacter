# Projected neutral-illustration controls (TPS template & 2.5D puppet)

Independent of the recorded [benchmark](../../benchmark/RESULTS.md) and sample outputs. Neither track is a proposed method or a complete relightable game character rig. Both are diagnostic controls that test whether 2D pixel metrics alone (PSNR / SSIM / LPIPS) can select a usable 3D facial rig.

See [the illustrated report](RESULTS.md), the [offline viewer](index.html) and the extracted CSV tables under [`results/`](results/) for quantitative comparisons on Heartwing and Skye.

## Methods

- **TPS template (`tps_template.py`)**: Fits a 2D thin-plate spline (`RBFInterpolator`, kernel `thin_plate_spline`, smoothing `0.002`, distances normalized by 144 px outer-eye span) from the neutral Heartwing MH.6 guide's 468 MediaPipe landmarks to the target identity's own neutral illustration (`01.png`). Applies the frontal warp (faded out toward the rear of the head and neck) to Basis and every control and corrective, keeping the guide's topology, expression deltas and drivers. Each eye receives a single rigid shift to preserve its diameter. It keeps the eyes and teeth shaded, while projecting `01.png` onto the annotated skin slot via an unlit `Emission` shader.
- **2.5D puppet (`puppet_25d.py`)**: Negative control for pixel metrics. Uses each identity's own neutral illustration (`01.png`) and MediaPipe's relative depth (`p.z * width`) at 468 landmarks padded with a static border, triangulated via Delaunay into a single open sheet with an unlit `Emission` shader. Each landmark borrows a Heartwing MH.6 front-skin vertex's evaluated displacement at each of 52 one-hot controls. Normally this is the nearest neutral match. For nine upper/lower inner-lip pairs, the guide's own `jawOpen` displacement separates the two sides before nearest matching so touching lips cannot collapse to one anchor. No expression reference is used. Has no separate eyes, teeth, tongue, or back of head. A nonzero sheet displacement for `tongueOut` is not evidence of a tongue; the image score still includes cue 10.

The italic comparison rows come from the current [main benchmark](../../benchmark/RESULTS.md). They are checked against its archived results on verification. The head strips and [mouth probes](../../benchmark/README.md#head-diagnostics) below the summary cover only the two experimental methods for each actor.

Both controls use the [benchmark color protocol](../../benchmark/README.md#face-protocol): one bounded linear RGB fit on the frontal 01 render per rig after lighting, frozen across all poses and views. Source renders and matched raw scores are retained.

Both projections use only the registered neutral illustration as their target image. They inherit motion from the [fitted Heartwing guide](../metahuman/README.md#authoring-and-evaluation), whose development used all 11 Heartwing drawings. They are not independent neutral-only training results. Neither projection is included in the main benchmark, neutral character files or example outputs.

## Reproduce

From the repository root with the [benchmark environment](../../benchmark/README.md#reproduction), [build the local Heartwing MH.6 master](../metahuman/README.md#reproduce) and use the published calibration and registered neutral crops, or first rebuild and publish the main suite. These commands run the same bounded joint search, fixed-frame response, 55 transitions, diagnostic panels and synchronized video as the main suite. They require neither body actions nor neck tests.

```sh
python tools/benchmark.py run --projected --optix
python tools/benchmark.py publish --projected
python tools/benchmark.py verify --projected
```

Omit `--optix` for CPU. Supply `--blender` or `--ffmpeg` if necessary. Verification alone uses the tracked evidence, not the scratch rigs, Blender, model downloads or an Internet connection.

The runner calls `surface.py` for neutral correspondences, then the Blender adapters for the selected tracks. Each temporary Blend in `scratch/projected-v2/rigs/<actor>/` is pinned to its input hashes. Use a new `--run-dir` after a guide, script or reference change. The archived render, geometry and diagnostic manifests must agree on the resulting rig digest. The [44 scored PNGs and their native views](results/scores.csv) use one joint selection per pose. The two characters are development examples, not a held-out test.
