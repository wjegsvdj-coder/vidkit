"""Procedural cinematic-horror renderer (Pillow + numpy -> ffmpeg). Works offline, 1 CPU core.
Usage:  python render_video.py --workdir PROJECT                 # full render (needs out/audio.m4a from make_audio.py)
        python render_video.py --workdir PROJECT --test 5 60 120  # PNG stills at those seconds -> out/test_*.png
        python render_video.py --workdir PROJECT --max-seconds 20 # quick smoke test"""
import json, math, re, subprocess, sys, time, wave, os, argparse
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter
_AS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
_ap = argparse.ArgumentParser()
_ap.add_argument("--workdir", default="."); _ap.add_argument("--test", nargs="*", type=float, default=None)
_ap.add_argument("--max-seconds", type=float, default=None)
ARGS = _ap.parse_args(); os.chdir(ARGS.workdir); os.makedirs("out", exist_ok=True)
W, H, FPS = 1280, 720, 24
TL = json.load(open("timeline.json")); U = TL["units"]; T = TL["total"]
TAIL = 3.5
NF = int(math.ceil((T + TAIL) * FPS))
if ARGS.max_seconds: NF = min(NF, int(ARGS.max_seconds * FPS))
FB = os.path.join(_AS, "Poppins-Bold.ttf"); FM = os.path.join(_AS, "Poppins-Medium.ttf")
rng = np.random.default_rng(7)

def font(p, s): return ImageFont.truetype(p, s)
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def back(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2 if x > 0 else 0.0

# ---------- audio envelope ----------
with wave.open("assets/voice.wav") as w:
    sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
a = np.concatenate([a, np.zeros(int(6 * sr), np.float32)])
hop = sr // FPS
NFA = int(math.ceil((T + TAIL) * FPS))
env = np.array([np.sqrt(np.mean(a[i*hop:(i+1)*hop] ** 2) + 1e-9) for i in range(NFA)])
env = env / np.percentile(env[env > 0.003], 95) if (env > 0.003).any() else env
sm = np.zeros(NFA); v = 0
for i in range(NFA): v = v * 0.75 + min(env[i], 1.4) * 0.25; sm[i] = v

# ---------- scenes ----------
scenes = []
for u in U:
    if not scenes or scenes[-1]["i"] != u["scene"]:
        scenes.append(dict(i=u["scene"], motif=u["motif"], start=u["start"]))
for k, s in enumerate(scenes): s["end"] = scenes[k+1]["start"] if k + 1 < len(scenes) else T + TAIL
scenes[0]["start"] = 0.0
PAL = {  # bg, fog
 "phone": ((5, 8, 15), (22, 38, 56)), "dark": ((5, 8, 14), (26, 40, 62)), "hum": ((4, 7, 14), (16, 40, 60)),
 "memory": ((14, 8, 4), (70, 44, 20)), "morning": ((12, 16, 24), (66, 80, 96)), "clock": ((8, 4, 6), (40, 14, 20)),
 "stairs": ((5, 6, 10), (24, 32, 50)), "drawer": ((9, 6, 4), (44, 30, 18)), "kitchen": ((3, 5, 11), (14, 24, 52)),
 "warm": ((12, 7, 4), (62, 40, 22)), "outro": ((3, 4, 8), (12, 18, 30)),
}
def pal_at(t):
    for k, s in enumerate(scenes):
        if s["start"] <= t < s["end"]:
            cur = PAL[s["motif"]]
            if k > 0 and t - s["start"] < 1.0:
                pv = PAL[scenes[k-1]["motif"]]; f = (t - s["start"]) / 1.0
                return tuple(tuple(pv[x][c] * (1 - f) + cur[x][c] * f for c in range(3)) for x in range(2)), s, k
            return cur, s, k
    return PAL["outro"], scenes[-1], len(scenes) - 1

# ---------- static layers ----------
gy, gx = np.mgrid[0:90, 0:160]; GX = gx / 160.0; GY = gy / 90.0
yy, xx = np.mgrid[0:H, 0:W]
r = np.sqrt(((xx - W/2) / (W/2)) ** 2 + ((yy - H/2) / (H/2)) ** 2)
vig = np.clip(1.05 - 0.78 * np.clip(r / 1.25, 0, 1) ** 2.0, 0.08, 1)
VIG = Image.fromarray((np.dstack([vig] * 3) * 255).astype(np.uint8), "RGB")
GRAIN = []
for _ in range(6):
    g = np.clip(rng.normal(128, 3.2, (H, W)), 0, 255).astype(np.uint8)
    GRAIN.append(Image.merge("RGB", [Image.fromarray(g)] * 3))
def make_glow(col, size=720):
    ys, xs = np.mgrid[0:size, 0:size]; d = np.sqrt((xs - size/2) ** 2 + (ys - size/2) ** 2) / (size/2)
    g = np.clip(1 - d, 0, 1) ** 2.2
    return Image.fromarray((np.dstack([g * col[0], g * col[1], g * col[2]])).astype(np.uint8), "RGB")
GLOW = {"cyan": make_glow((120, 210, 255)), "blue": make_glow((50, 110, 255)), "amber": make_glow((255, 150, 50)),
        "red": make_glow((220, 30, 30)), "pale": make_glow((190, 210, 235))}
def glow_add(img, name, cx, cy, k, scale=1.0):
    if k <= 0.01: return
    g = GLOW[name]
    if scale != 1.0: g = g.resize((int(g.width * scale), int(g.height * scale)), Image.BILINEAR)
    lut = [int(i * min(k, 1.6)) if int(i * min(k, 1.6)) < 256 else 255 for i in range(256)]
    g = g.point(lut * 3)
    x0, y0 = int(cx - g.width / 2), int(cy - g.height / 2)
    bx0, by0, bx1, by1 = max(0, x0), max(0, y0), min(W, x0 + g.width), min(H, y0 + g.height)
    if bx1 <= bx0 or by1 <= by0: return
    reg = img.crop((bx0, by0, bx1, by1)); gg = g.crop((bx0 - x0, by0 - y0, bx1 - x0, by1 - y0))
    img.paste(ImageChops.add(reg, gg), (bx0, by0))

def fog_img(t, pal, level):
    bg, fg = pal
    v = (np.sin(GX * 6.3 + t * 0.21) * 0.5 + np.sin(GY * 8.1 - t * 0.17 + GX * 2) * 0.5
         + np.sin((GX + GY) * 5.2 + t * 0.13) * 0.4 + np.sin(GX * 11 - GY * 3 + t * 0.29) * 0.25)
    v = np.clip((v + 1.2) / 2.8, 0, 1) ** 1.6 * level
    arr = np.zeros((90, 160, 3))
    for c in range(3): arr[..., c] = bg[c] + v * (fg[c] - bg[c])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").resize((W, H), Image.BICUBIC)

# ---------- text layers ----------
def fit_font(path, text, maxw, start, minsize=30):
    s = start
    while s > minsize:
        f = font(path, s)
        if f.getlength(text) <= maxw: return f
        s -= 6
    return font(path, minsize)
def wrap(text, f, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines
def sub_layer(text):
    f = font(FM, 38); lines = wrap(text, f, 1080)
    lh = 58; im = Image.new("RGBA", (1160, lh * len(lines) + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        d.text((im.width / 2, 12 + i * lh), ln, font=f, fill=(235, 235, 235, 255), anchor="ma", stroke_width=4, stroke_fill=(0, 0, 0, 255))
    return im
def big_layer(text, style):
    col = {"red": (205, 36, 36), "white": (240, 240, 240), "small": (240, 240, 240)}.get(style, (240, 240, 240))
    f = fit_font(FB, text, 1020, 90 if style == "small" else (210 if re.match(r"^\d:\d\d$", text) else 120))
    asc, desc = f.getmetrics(); w = int(f.getlength(text)) + 160; h = asc + desc + 120
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((w / 2, h / 2), text, font=f, fill=col + (255,), anchor="mm")
    gl = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(gl).text((w / 2, h / 2), text, font=f, fill=col + (255,), anchor="mm")
    gl = gl.filter(ImageFilter.GaussianBlur(20)); gl = Image.blend(Image.new("RGBA", (w, h), (0, 0, 0, 0)), gl, 0.9)
    return Image.alpha_composite(gl, im)
for u in U:
    u["_sub"] = sub_layer(u["text"])
    u["_big"] = big_layer(*u["big"]) if u["big"] else None
def put(img, layer, cx, cy, op=1.0, scale=1.0):
    if op <= 0.01: return
    if scale != 1.0: layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))), Image.BILINEAR)
    a = layer.getchannel("A")
    if op < 1: a = a.point([int(i * op) for i in range(256)])
    img.paste(layer.convert("RGB"), (int(cx - layer.width / 2), int(cy - layer.height / 2)), a)

# ---------- SFX events ----------
EVENTS = []
for u in U:
    for s in u["sfx"]: EVENTS.append((u["start"] + 0.05, s))
def active(name, t, dur): return any(n == name and 0 <= t - e < dur for e, n in EVENTS)

# ---------- motif drawing ----------
F52 = font(FB, 52); F28 = font(FB, 26); F26 = font(FM, 24)
def d_phone(img, d, t, ts, rms, ringing, dim=1.0):
    cx, cy = 640, 330
    p = (0.55 + 0.45 * math.sin(t * 2 * math.pi * 2.2)) if ringing else 0.6
    glow_add(img, "cyan", cx, cy, (0.45 + 0.4 * p) * dim, 1.1)
    d.rounded_rectangle([cx - 105, cy - 205, cx + 105, cy + 205], 26, fill=(12, 12, 16), outline=(40, 44, 54), width=3)
    sc = (int((40 + 150 * p) * dim), int((60 + 165 * p) * dim), int((72 + 170 * p) * dim))
    d.rounded_rectangle([cx - 91, cy - 190, cx + 91, cy + 190], 18, fill=sc)
    d.text((cx, cy - 30), "पापा", font=F52, fill=(8, 18, 28), anchor="mm")
    d.text((cx, cy + 25), "2:13", font=F28, fill=(20, 40, 55), anchor="mm")
    d.ellipse([cx - 58, cy + 120, cx - 22, cy + 156], fill=(30, 160, 80)); d.ellipse([cx + 22, cy + 120, cx + 58, cy + 156], fill=(190, 40, 40))
def d_hum(img, d, t, ts, rms, ringing):
    d_phone(img, d, t, ts, rms, False, 0.55)
    for i in range(4):
        ph = ((t * 0.45) + i / 4) % 1; rad = 150 + ph * 480; al = (1 - ph) * (0.35 + 0.9 * rms)
        c = (0, int(min(255, 190 * al)), int(min(255, 255 * al))); d.ellipse([640 - rad, 370 - rad * 0.8, 640 + rad, 370 + rad * 0.8], outline=c, width=3)
def d_dark(img, d, t, ts, rms, ringing):
    glow_add(img, "pale", 1010, 190, 0.22, 0.9)
    d.rectangle([930, 110, 1090, 290], outline=(46, 62, 88), width=3); d.line([1010, 110, 1010, 290], fill=(46, 62, 88), width=2); d.line([930, 200, 1090, 200], fill=(46, 62, 88), width=2)
    d.rectangle([300, 480, 980, 640], fill=(5, 7, 11))   # bed shape
def d_memory(img, d, t, ts, rms, ringing):
    glow_add(img, "amber", 640, 330, 0.5 + 0.2 * math.sin(t * 0.8), 1.3)
    d.ellipse([560, 250, 720, 410], fill=(120, 80, 36)); d.ellipse([590, 235, 750, 395], fill=(18, 10, 5))
def d_morning(img, d, t, ts, rms, ringing):
    glow_add(img, "pale", 640, 220, 0.55, 1.35)
    for x0 in (470, 650): d.rectangle([x0, 90, x0 + 160, 420], outline=(150, 165, 185), width=4)
    d.line([470, 255, 810, 255], fill=(150, 165, 185), width=4)
    d.polygon([(470, 420), (810, 420), (1000, 700), (300, 700)], fill=(24, 30, 40))
def d_clock(img, d, t, ts, rms, ringing):
    glow_add(img, "red", 640, 340, 0.35 + 0.15 * math.sin(t * 5), 1.4)
def d_stairs(img, d, t, ts, rms, ringing):
    vx, vy = 640, 300
    for i in range(14):
        s = 0.86 ** i; w = 1000 * s; h = 560 * s; b = max(8, int(70 * s))
        d.rectangle([vx - w / 2, vy - h * 0.2, vx + w / 2, vy + h * 0.8], outline=(b, b + 4, b + 12), width=2)
        d.line([vx - w / 2, vy + h * 0.8, vx + w / 2, vy + h * 0.8], fill=(b + 6, b + 8, b + 18), width=3)
    glow_add(img, "amber", 640, 330, 0.18 + 0.12 * rng.random(), 0.7)
def d_kitchen(img, d, t, ts, rms, ringing):
    d.rectangle([380, 400, 880, 640], fill=(8, 10, 16), outline=(34, 38, 52), width=3)
    glow_add(img, "blue", 630, 470, 0.55 + 0.25 * rng.random(), 1.0)
    for i in range(18):
        a = i / 18 * 2 * math.pi; x = 630 + 58 * math.cos(a); y = 470 + 22 * math.sin(a); h = 12 + 9 * rng.random()
        d.ellipse([x - 5, y - h, x + 5, y + 3], fill=(70, 140, 255))
    d.ellipse([920 - 36, 230 - 36, 920 + 36, 230 + 36], fill=(6, 8, 14), outline=(34, 64, 120), width=2); d.rounded_rectangle([878, 268, 962, 640], 30, fill=(6, 8, 14), outline=(34, 64, 120), width=2)
    glow_add(img, "blue", 860, 440, 0.12, 0.9)
def d_drawer(img, d, t, ts, rms, ringing):
    glow_add(img, "amber", 700, 300, 0.42, 1.2)
    d.rounded_rectangle([470, 280, 610, 540], 18, fill=(22, 22, 26), outline=(62, 62, 72), width=3)
    d.rectangle([486, 300, 594, 360], fill=(14, 16, 14))
    for i in range(4):
        for j in range(3): d.ellipse([492 + j * 38, 382 + i * 36, 512 + j * 38, 400 + i * 36], fill=(54, 54, 62))
    note = Image.new("RGBA", (300, 170), (0, 0, 0, 0)); nd = ImageDraw.Draw(note)
    nd.rectangle([0, 0, 299, 169], fill=(214, 200, 168, 255)); nd.text((150, 85), "दो तेरह.\nगैस. माँ.", font=font(FB, 38), fill=(40, 30, 24, 255), anchor="mm", align="center")
    note = note.rotate(7, expand=True, resample=Image.BICUBIC); put(img, note, 790, 430, 0.95)
def d_warm(img, d, t, ts, rms, ringing):
    glow_add(img, "amber", 640, 360, 0.5 + 0.1 * math.sin(t), 1.5)
def d_outro(img, d, t, ts, rms, ringing):
    glow_add(img, "cyan", 640, 560, 0.18 + 0.12 * math.sin(t * 2), 0.6)
MOT = dict(phone=d_phone, dark=d_dark, hum=d_hum, memory=d_memory, morning=d_morning, clock=d_clock, stairs=d_stairs,
           drawer=d_drawer, kitchen=d_kitchen, warm=d_warm, outro=d_outro)

def frame(f):
    t = f / FPS
    pal, sc, k = pal_at(t)
    rms = sm[min(f, NFA - 1)]
    flick = 1.0
    if sc["motif"] in ("clock", "stairs", "kitchen") and rng.random() < 0.06: flick = 0.55
    img = fog_img(t, pal, (0.55 + 0.35 * rms) * flick)
    d = ImageDraw.Draw(img)
    MOT[sc["motif"]](img, d, t, t - sc["start"], rms, active("ring", t, 3.2))
    # shake on knock / boom
    if active("knock", t, 1.6) or active("boom", t, 0.5):
        dx, dy = int(rng.integers(-4, 5)), int(rng.integers(-3, 4)); img = ImageChops.offset(img, dx, dy)
    img = ImageChops.multiply(img, VIG)
    # big keyword
    for u in U:
        if u["_big"] is not None and u["start"] - 0.05 <= t < u["end"] + 0.5:
            a = t - u["start"]; op = clamp(min(a / 0.15 + 0.2, 1) * (1 - clamp((t - u["end"]) / 0.5)))
            if u["big"][1] == "small": put(img, u["_big"], 640, 330, op, 0.8 + 0.2 * back(a / 0.4))
            else: put(img, u["_big"], 640, 320, op, 0.7 + 0.3 * back(a / 0.35))
    # subtitle
    for u in U:
        if u["start"] - 0.1 <= t < u["end"] + 0.2:
            op = clamp(min((t - (u["start"] - 0.1)) / 0.15, (u["end"] + 0.2 - t) / 0.2))
            put(img, u["_sub"], 640, 640 - u["_sub"].height / 2 + 10, op); break
    img = ImageChops.add(img, GRAIN[f % 6], 1.0, -128)
    # dips: scene-start, intro, outro
    dip = 1.0
    if k > 0 and t - sc["start"] < 0.5: dip = 0.25 + 0.75 * (t - sc["start"]) / 0.5
    dip = min(dip, clamp(t / 1.5 + 0.0), clamp((T + TAIL - t) / 3.0))
    if dip < 1: img = img.point([int(i * dip) for i in range(256)] * 3)
    return img

if __name__ == "__main__":
    if ARGS.test is not None:
        t0 = time.time()
        for tt in ARGS.test: frame(int(tt * FPS)).save(f"out/test_{tt:06.1f}.png")
        print(f"{(time.time()-t0)/max(1,len(ARGS.test)):.3f}s per frame (incl. save)")
    else:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
               "-i", "-", "-i", "out/audio.m4a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p",
               "-c:a", "copy", "-shortest", "-movflags", "+faststart"] + (["-t", f"{NF / FPS:.2f}"] if ARGS.max_seconds else []) + ["out/final_video.mp4"]
        ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        for f in range(NF):
            ff.stdin.write(frame(f).tobytes())
            if f % 480 == 0: print(f"frame {f}/{NF}  {time.time()-t0:.0f}s", flush=True)
        ff.stdin.close(); ff.wait(); print("DONE", f"{time.time()-t0:.0f}s")
