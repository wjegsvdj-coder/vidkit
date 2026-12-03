"""QA gate for a finished video: streams, duration, loudness, frame contact sheet.
Usage: python qa_check.py VIDEO.mp4 [--expect-seconds 398] [--out out/qa]  -> prints PASS/FAIL, writes <out>_sheet.png"""
import argparse, json, re, subprocess, sys, os
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--expect-seconds", type=float, default=None)
ap.add_argument("--out", default="out/qa"); a = ap.parse_args()
os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
p = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height:format=duration,size", "-of", "json", a.video]))
kinds = [s["codec_type"] for s in p["streams"]]; dur = float(p["format"]["duration"]); size = int(p["format"]["size"])
fails = []
if "video" not in kinds: fails.append("no video stream")
if "audio" not in kinds: fails.append("no audio stream")
if size < 100_000: fails.append("file too small")
if a.expect_seconds and abs(dur - a.expect_seconds) > 3: fails.append(f"duration {dur:.1f}s vs expected {a.expect_seconds:.1f}s")
out = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
li = re.findall(r"I:\s+(-?[\d.]+) LUFS", out); pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", out)
lufs = float(li[-1]) if li else None; peak = float(pk[-1]) if pk else None
if lufs is None or lufs < -24 or lufs > -9: fails.append(f"loudness {lufs} LUFS out of range")
if peak is not None and peak > -0.5: fails.append(f"true peak {peak} dBFS clips")
ts = [dur * f for f in (0.02, 0.2, 0.4, 0.6, 0.8, 0.97)]
sheet = Image.new("RGB", (1280, 1080))
for i, t in enumerate(ts):
    fp = f"{a.out}_{i}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", a.video, "-frames:v", "1", fp], check=False)
    if os.path.exists(fp): sheet.paste(Image.open(fp).resize((640, 360)), ((i % 2) * 640, (i // 2) * 360))
sheet.save(f"{a.out}_sheet.png")
print(f"duration {dur:.1f}s  size {size/1e6:.1f}MB  loudness {lufs} LUFS  peak {peak} dBFS  streams {kinds}")
print("FAIL: " + "; ".join(fails) if fails else "PASS (also LOOK at the contact sheet: text overlap, black frames, wrong scenes)")
sys.exit(1 if fails else 0)
