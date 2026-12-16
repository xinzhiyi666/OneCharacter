# Neutral transfer experiment

Independent of the recorded benchmark and sample outputs. This is not a finished
character rig or a result for a proposed method.

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P experiments/neutral-transfer/nearest.py
```

**Nearest** reads Heartwing's neutral Rodin 3D Modeling bust, the [locally assembled MH.6](../metahuman/README.md#reproduce)
full-body master and their two neutral camera transforms in
`benchmark/calibration.json`. It aligns the eyes and front depth, then copies
the closest evaluated MH.6 skin displacement within 15 mm to each eligible vertex
for each of 52 isolated controls. This linear probe does not transfer driver interactions. Only the new bust and its own texture remain in
`scratch/experiments/neutral-transfer/nearest.blend`. The JSON beside it records
source hashes and coverage. No score, reference illustration or posed scan
participates in the transfer.

This produces real 3D shape keys, but no new lip openings, eye surfaces, dental
geometry or tongue. Do not export this high-resolution study as a playable rig.

**Possible extension, not implemented:** use a regularized 3D thin-plate spline
as an offline initialization for surface registration. Constrain eyelids and lips
separately, transfer local deformation gradients, and bake the result into a
common mesh with its own UVs and moving internal parts. Check it at profile and
in motion before considering a game export. Neither a front-projected texture
nor a 2.5D image puppet supplies this geometry.
