"""Evaluate Epic's LOD0 MetaHuman face with OpenRigLogic in DNA centimeters."""

import csv
import json

from common import CONTROLS, MAPPING

import dna
import numpy as np
import riglogic
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation


def read_dna(path):
    stream = dna.FileStream(str(path), dna.FileStream.AccessMode_Read, dna.FileStream.OpenMode_Binary)
    reader = dna.BinaryStreamReader(stream, dna.DataLayer_All)
    reader.read()
    if not dna.Status.isOk():
        raise RuntimeError(f"Could not read DNA {path}: {dna.Status.get()}")
    return reader


def arkit(reader, path):
    mapping = json.loads(path.read_text(encoding="utf-8"))
    poses = [s.lower() for s in mapping["poses"]]
    raw = [reader.getRawControlName(i).lower().replace(".", "_") for i in range(reader.getRawControlCount())]
    with (CONTROLS / "expressions-24fps.csv").open(newline="", encoding="ascii") as file:
        names = next(csv.reader(file))[3:]
    if set(map(str.lower, names)) - set(poses) != {"mouthclose"}:
        raise ValueError("Expected the installed UE 5.6 pose set")
    weights = np.zeros((len(raw), len(names)))
    for key, values in mapping["curves"].items():
        if key not in raw:
            # The 5.6 animation asset and MH.6 solver name this control differently.
            if key == "ctrl_expressions_tonguerolldown":
                key = "ctrl_expressions_tonguebenddown"
            elif max(map(abs, values)) > 0.01:
                raise ValueError(f"No DNA mapping for {key}")
            else:
                continue
        for j, name in enumerate(names):
            if name != "mouthClose":
                weights[raw.index(key), j] = values[poses.index(name.lower())] - values[0]
    # No named MouthClose exists on the UE 5.6 pose asset.
    for suffix in ("ul", "ur", "dl", "dr"):
        weights[raw.index("ctrl_expressions_mouthlipstogether" + suffix), names.index("mouthClose")] = 1
    weights[np.abs(weights) < 0.001] = 0
    if not (np.abs(weights).max(axis=0) > 0).all():
        raise ValueError("Missing ARKit controls")
    return names, weights


def xyz(getter, *args):
    return np.column_stack([getattr(getter[0], getter[1] + a + "s")(*args) for a in "XYZ"])


def topology(reader, m):
    polygons = [reader.getFaceVertexLayoutIndices(m, i) for i in range(reader.getFaceCount(m))]
    triangles = np.array([(f[0], f[j], f[j + 1]) for f in polygons for j in range(1, len(f) - 1)])
    tex = np.column_stack((reader.getVertexTextureCoordinateUs(m), reader.getVertexTextureCoordinateVs(m)))
    uv = tex[np.asarray(reader.getVertexLayoutTextureCoordinateIndices(m))[triangles]]
    return np.asarray(reader.getVertexLayoutPositionIndices(m))[triangles], uv


class EpicRig:
    def __init__(self, path, mapping=MAPPING):
        self.reader = r = read_dna(path)
        if r.getDBName() != "MH.6" or r.getJointCount() != 870 or r.getVertexPositionCount(0) != 24049:
            raise ValueError("Expected the UE 5.6 MH.6 face. Run experiments/metahuman/bootstrap.py --ue ...")
        self.names, self.mapping = arkit(r, mapping)
        cfg = riglogic.Configuration()
        cfg.rotationType = riglogic.RotationType_Quaternions
        self.logic = riglogic.RigLogic(r, cfg)
        self.instance = riglogic.RigInstance(self.logic)
        self.instance.setLOD(0)
        self.joints = np.asarray(self.logic.getNeutralJointValues()).reshape(-1, 10)
        self.parents = parents = np.array([r.getJointParentIndex(i) for i in range(len(self.joints))])
        depth = np.zeros_like(parents)
        for i in range(1, len(depth)):
            depth[i] = depth[parents[i]] + 1
        self.levels = [np.flatnonzero(depth == d) for d in range(1, depth.max() + 1)]
        self.bind_inv = np.linalg.inv(self.transforms())
        self.ranges, self.faces, self.uv = {}, {}, {}
        pos, js, ws, dv, verts, bs = [], [], [], [], [], []
        offset = 0
        for m, name in [(0, "head"), (1, "teeth"), (3, "left"), (4, "right")]:
            count = r.getVertexPositionCount(m)
            self.ranges[name] = slice(offset, offset + count)
            self.faces[name], self.uv[name] = topology(r, m)
            pos.append(xyz((r, "getVertexPosition"), m))
            for vi in range(count):
                js.append(r.getSkinWeightsJointIndices(m, vi))
                ws.append(r.getSkinWeightsValues(m, vi))
            for i in range(r.getBlendShapeTargetCount(m)):
                ids = r.getBlendShapeTargetVertexIndices(m, i)
                if len(ids):
                    verts.append(np.array(ids) * 3 + offset * 3)
                    bs.append(np.full(len(ids), r.getBlendShapeChannelIndex(m, i)))
                    dv.append(xyz((r, "getBlendShapeTargetDelta"), m, i))
            offset += count
        self.rest = np.concatenate(pos)
        pointers = np.cumsum([0] + [len(x) for x in js])
        self.skin = csr_matrix(
            (np.concatenate(ws), np.concatenate(js), pointers), shape=(offset, len(self.parents))
        )
        if not np.allclose(self.skin.sum(1), 1, atol=0.001):
            raise ValueError("Incomplete skin data")
        self.corrections = None
        if len(dv):
            self.corrections = csr_matrix(
                (
                    np.concatenate(dv).ravel(),
                    (
                        (np.concatenate(verts)[:, None] + np.arange(3)).ravel(),
                        np.repeat(np.concatenate(bs), 3),
                    ),
                ),
                shape=(offset * 3, r.getBlendShapeChannelCount()),
            )

    def transforms(self, change=None):
        base = self.joints
        x = np.tile(np.eye(4), (len(base), 1, 1))
        x[:, :3, 3] = base[:, :3]
        rot = Rotation.from_quat(base[:, 3:7]).as_matrix()
        scale = base[:, 7:]
        if change is not None:
            x[:, :3, 3] += change[:, :3]
            rot = rot @ Rotation.from_quat(change[:, 3:7]).as_matrix()
            scale = scale + change[:, 7:]
        x[:, :3, :3] = rot * scale[:, None, :]
        for ids in self.levels:
            x[ids] = x[self.parents[ids]] @ x[ids]
        return x

    def evaluate(self, weights):
        ctrl = np.clip(self.mapping @ weights, 0, 1)
        inst = self.instance
        for i, value in enumerate(ctrl):
            inst.setRawControl(i, float(value))
        self.logic.calculate(inst)
        matrices = self.transforms(np.asarray(inst.getJointOutputs()).reshape(-1, 10)) @ self.bind_inv
        skin = (self.skin @ matrices[:, :3].reshape(-1, 12)).reshape(-1, 3, 4)
        p = self.rest
        if self.corrections is not None:
            corrections = self.corrections @ np.asarray(inst.getBlendShapeOutputs())
            p = p + corrections.reshape(-1, 3)
        return np.einsum("vij,vj->vi", skin[:, :, :3], p) + skin[:, :, 3]
