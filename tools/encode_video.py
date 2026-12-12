"""Encode consecutive PNGs at 24 fps. Labels never change poses."""
import argparse
import csv
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw

parser = argparse.ArgumentParser()
parser.add_argument("frames", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--ffmpeg", default="ffmpeg")
parser.add_argument("--clip", choices=["expressions", "isolated-52", "accurig-mixamo"])
args = parser.parse_args()
files = sorted(args.frames.glob("*.png"))
if not files or any(p.name != f"{i:04}.png" for i, p in enumerate(files, 1)):
    parser.error("Expected consecutive PNGs starting at 0001.png")
if args.output.exists():
    parser.error("Choose a new output path to preserve the archived video")

labels = []
if args.clip:
    kind = "body" if args.clip == "accurig-mixamo" else "face"
    controls = Path(__file__).resolve().parents[1] / "inputs/controls" / kind
    with (controls / f"{args.clip}-24fps.csv").open(newline="") as stream:
        labels = list(csv.DictReader(stream))
    if len(files) != len(labels):
        parser.error("Frame count does not match the selected control sequence")

with Image.open(files[0]) as first:
    width, height = first.size
size = (width, height + (48 if labels else 0))
cmd = [args.ffmpeg, "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", f"{size[0]}x{size[1]}", "-r", "24", "-i", "-", "-c:v", "libx264",
       "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(args.output)]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    for i, path in enumerate(files):
        with Image.open(path) as image:
            if image.size != (width, height):
                raise ValueError(f"Unexpected dimensions: {path}")
            canvas = Image.new("RGB", size, "#20262b")
            canvas.paste(image, (0, 0))
        if labels:
            row = labels[i]
            if args.clip == "accurig-mixamo":
                cue = row["action"].replace("_", " ")
                caption = f"AccuRIG / Rokoko  |  Source frame {row['source_frame']}  |  24 fps"
            elif args.clip == "isolated-52":
                cue = row["cue"]
                status = "Single channel"
                caption = f"Weight {float(row[cue]):.2f}  |  {status}"
            else:
                cue = row["cue"]
                caption = ("tongueOut: unsupported by this source rig" if float(row["tongueOut"])
                           else "Authored controls / 24 fps")
            draw = ImageDraw.Draw(canvas)
            draw.text((10, height + 7), cue, fill="white")
            draw.text((10, height + 25), caption, fill="#c3d0d4")
        proc.stdin.write(canvas.tobytes())
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("Encoding failed")
subprocess.run([args.ffmpeg, "-v", "error", "-xerror", "-i", str(args.output), "-f", "null", "-"], check=True)
