"""Insert shots — close-up objects. Ek hi plate repeat hone se video sasta lagta hai.

Har 20-30 second me ek insert: chabhi, darwaza, ghadi, lalten, pair ka nishan,
rassi, register, aaina. Sab code se, 1920x1080.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _bg(w, h, tone=(18, 17, 20)):
    r = np.random.default_rng(4)
    arr = np.zeros((h, w, 3), dtype=float)
    for c in range(3):
        arr[..., c] = tone[c]
    vign = np.clip(1.2 - ((np.mgrid[0:h, 0:w][1] - w / 2) ** 2 / (w * w) +
                          (np.mgrid[0:h, 0:w][0] - h / 2) ** 2 / (h * h)) * 1.4, 0, 1)
    arr *= vign[..., None]
    arr += r.normal(0, 4, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def key(im, cx=960, cy=560, s=1.0):
    d = ImageDraw.Draw(im)
    col = (196, 176, 132)
    d.ellipse([cx - 150 * s, cy - 150 * s, cx + 40 * s, cy + 40 * s], outline=col, width=int(26 * s))
    d.ellipse([cx - 60 * s, cy - 60 * s, cx + 10 * s, cy + 10 * s], outline=(150, 132, 100), width=int(14 * s))
    d.rectangle([cx + 30 * s, cy - 66 * s, cx + 330 * s, cy - 34 * s], fill=col)
    for i, x in enumerate((250, 290, 320)):
        d.rectangle([cx + x * s, cy - 34 * s, cx + (x + 16) * s, cy + (10 + i * 6) * s], fill=col)
    return im


def door(im, cx=960, cy=520):
    d = ImageDraw.Draw(im)
    d.rectangle([cx - 320, cy - 420, cx + 320, cy + 460], fill=(46, 40, 38))
    d.rectangle([cx - 280, cy - 380, cx + 280, cy + 460], fill=(32, 28, 28))
    d.ellipse([cx + 210, cy + 10, cx + 250, cy + 50], fill=(170, 148, 110))
    for y in range(cy - 340, cy + 400, 90):
        d.line([cx - 270, y, cx + 270, y], fill=(24, 22, 22), width=4)
    return im


def clock(im, cx=960, cy=540, r=260, hh=12, mm=0):
    d = ImageDraw.Draw(im)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(198, 190, 172), width=14)
    for i in range(12):
        a = i * np.pi / 6
        d.line([cx + np.sin(a) * (r - 30), cy - np.cos(a) * (r - 30),
                cx + np.sin(a) * (r - 8), cy - np.cos(a) * (r - 8)], fill=(180, 172, 156), width=6)
    a = (hh % 12) * np.pi / 6 + mm * np.pi / 360
    d.line([cx, cy, cx + np.sin(a) * r * 0.5, cy - np.cos(a) * r * 0.5], fill=(210, 200, 180), width=12)
    a2 = mm * np.pi / 30
    d.line([cx, cy, cx + np.sin(a2) * r * 0.78, cy - np.cos(a2) * r * 0.78], fill=(210, 200, 180), width=8)
    return im


def lamp(im, cx=960, cy=560):
    d = ImageDraw.Draw(im)
    d.rectangle([cx - 6, cy - 120, cx + 6, cy + 240], fill=(70, 62, 54))
    d.polygon([(cx - 110, cy - 120), (cx + 110, cy - 120), (cx + 70, cy - 260), (cx - 70, cy - 260)],
              fill=(120, 106, 88))
    arr = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    dist = np.sqrt((xx - cx) ** 2 + (yy - (cy - 120)) ** 2)
    arr += np.clip(1 - dist / 520, 0, 1)[..., None] ** 2 * np.array([120, 96, 50])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def footprint(im, cx=960, cy=620):
    d = ImageDraw.Draw(im)
    for i, dx in enumerate((-140, 60, 260)):
        d.ellipse([cx + dx, cy - 60 + i * 10, cx + dx + 90, cy + 60 + i * 10], fill=(120, 126, 118))
        d.ellipse([cx + dx + 18, cy + 60 + i * 10, cx + dx + 34, cy + 86 + i * 10], fill=(120, 126, 118))
        d.ellipse([cx + dx + 44, cy + 62 + i * 10, cx + dx + 60, cy + 92 + i * 10], fill=(120, 126, 118))
    return im


def rope(im, cx=960, cy=540):
    d = ImageDraw.Draw(im)
    for k in range(6):
        d.arc([cx - 200, cy - 160 + k * 34, cx + 200, cy + 160 + k * 34], 200, 340,
              fill=(150, 128, 92), width=12)
    d.line([cx, cy - 190, cx, cy - 60], fill=(150, 128, 92), width=12)
    return im


def register(im, cx=960, cy=560):
    d = ImageDraw.Draw(im)
    d.rectangle([cx - 380, cy - 260, cx + 380, cy + 280], fill=(74, 62, 48))
    d.rectangle([cx - 340, cy - 230, cx + 340, cy + 250], fill=(206, 194, 166))
    for i, y in enumerate(range(cy - 190, cy + 230, 46)):
        d.line([cx - 300, y, cx + 300, y], fill=(150, 138, 116), width=3)
        d.line([cx - 290, y - 16, cx - 120, y - 16], fill=(60, 52, 44), width=5)
    return im


def mirror(im, cx=960, cy=520):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([cx - 260, cy - 380, cx + 260, cy + 380], radius=120, fill=(38, 40, 46))
    d.rounded_rectangle([cx - 230, cy - 350, cx + 230, cy + 350], radius=110, fill=(64, 70, 82))
    arr = np.asarray(im).astype(float)
    yy, xx = np.mgrid[0:im.height, 0:im.width]
    band = np.clip(1 - np.abs((xx - cx) - (yy - cy) * 0.4) / 120, 0, 1) * 40
    arr += band[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


KINDS = {"key": key, "door": door, "clock": clock, "lamp": lamp,
         "footprint": footprint, "rope": rope, "register": register, "mirror": mirror}


def make(kind, path, w=1920, h=1080):
    im = _bg(w, h)
    im = KINDS[kind](im)
    im = im.filter(ImageFilter.GaussianBlur(0.5))
    arr = np.asarray(im).astype(float) + np.random.default_rng(9).normal(0, 5, (h, w, 3))
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path)
    return path
