"""Author evaluation controls; these are not inferred ARKit measurements."""
import csv
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "inputs" / "controls" / "face"
paired = "browDown browOuterUp cheekSquint eyeBlink eyeLookDown eyeLookIn eyeLookOut eyeLookUp eyeSquint eyeWide mouthDimple mouthFrown mouthLowerDown mouthPress mouthSmile mouthStretch mouthUpperUp noseSneer".split()
single = "browInnerUp cheekPuff jawForward jawLeft jawOpen jawRight mouthClose mouthFunnel mouthLeft mouthPucker mouthRight mouthRollLower mouthRollUpper mouthShrugLower mouthShrugUpper tongueOut".split()
names = sorted(single + [p+s for p in paired for s in ("Left","Right")])
assert len(set(names)) == 52
poses = [
    ("01 Neutral",{}),
    ("02 Smile",dict(mouthSmile=.67,cheekSquint=.24)),
    ("03 Laugh",dict(mouthSmile=.90,cheekSquint=.66,eyeSquint=.43,jawOpen=.62,mouthUpperUp=.27)),
    ("04 Focused",dict(browDown=.43,eyeSquint=.24,mouthPress=.22)),
    ("05 Surprised",dict(browInnerUp=.67,browOuterUp=.53,eyeWide=.76,jawOpen=.44)),
    ("06 Worried",dict(browInnerUp=.60,mouthFrown=.26,jawOpen=.12)),
    ("07 Sad",dict(browInnerUp=.56,mouthFrown=.51,eyeLookDown=.24)),
    ("08 Angry",dict(browDown=.76,eyeSquint=.36,noseSneer=.36,mouthPress=.34)),
    ("09 Resolved",dict(browDown=.23,mouthPress=.26,eyeSquint=.12)),
    ("10 Tongue extension",dict(jawOpen=.36,tongueOut=1)),
    ("11 Relaxed blink",dict(eyeBlink=1)),
    ("Neutral",{})]
def expand(d):
    return {n:d.get(n,d.get(n.removesuffix("Left").removesuffix("Right"),0)) for n in names}
def output(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/name).open("w",newline="",encoding="ascii") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(["frame","seconds","cue",*names])
        for i,(label,vals) in enumerate(rows):
            w.writerow([i,round(i/24,6),label,*[round(vals.get(n,0),5) for n in names]])
rows=[];a=expand({})
for label,d in poses:
    b=expand(d)
    for i in range(24):
        t=min(1,(i+1)/(10 if label!="11 Relaxed blink" else 4));t=t*t*(3-2*t)
        rows.append((label,{n:(1-t)*a[n]+t*b[n] for n in names}))
    a=b
output("expressions-24fps.csv",rows)
output("isolated-52-24fps.csv",[(n,{n:1-abs(i-12)/12}) for n in names for i in range(25)])
