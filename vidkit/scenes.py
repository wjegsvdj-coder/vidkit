"""Painted background plates — pure numpy + PIL, zero credits, zero AI images."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 2048, 1152

PALETTES = {
    "dawn":  ((92, 110, 150), (232, 190, 138)),
    "day":   ((110, 138, 178), (236, 206, 158)),
    "noon":  ((86, 126, 170), (226, 204, 164)),
    "dusk":  ((78, 84, 118), (206, 148, 104)),
    "night": ((28, 34, 58), (78, 84, 106)),
    "storm": ((70, 76, 92), (150, 150, 150)),
}
HILLS = {
    "dawn":  [(700, (132, 134, 98), 64), (830, (96, 110, 74), 42)],
    "day":   [(700, (128, 132, 96), 70), (820, (92, 108, 72), 46)],
    "noon":  [(690, (140, 140, 104), 58), (815, (104, 116, 80), 40)],
    "dusk":  [(700, (96, 96, 78), 70), (830, (74, 84, 60), 44)],
    "night": [(700, (44, 48, 58), 66), (830, (32, 36, 46), 40)],
    "storm": [(700, (96, 98, 92), 60), (830, (74, 78, 72), 38)],
}
GROUND = {"dawn": (96, 108, 62), "day": (92, 106, 60), "noon": (104, 112, 66),
          "dusk": (84, 90, 58), "night": (38, 44, 40), "storm": (78, 82, 64)}


def _rng(seed):
    return np.random.default_rng(seed)


def _grad(top, bot, h, w):
    t = np.linspace(0, 1, h)[:, None, None]
    return (np.array(top)[None, None, :] * (1 - t) + np.array(bot)[None, None, :] * t) * np.ones((h, w, 1))


def _noise(seed, h, w, scale=4, amp=9):
    r = _rng(seed)
    n = r.normal(0, 1, (h // scale + 2, w // scale + 2))
    n = (n - n.min()) / (np.ptp(n) + 1e-6) * 255
    up = np.array(Image.fromarray(n.astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float)
    return (up - 127.5) / 127.5 * amp


def _hill_mask(h, w, base_y, rough, seed):
    r = _rng(seed)
    xs = np.arange(w)
    ys = base_y + np.sin(xs * 0.0035) * rough + np.sin(xs * 0.0095 + 1.4) * rough * 0.4
    ys += np.interp(xs, np.linspace(0, w, 12), r.normal(0, rough * 0.35, 12))
    m = np.zeros((h, w), dtype=np.uint8)
    yy = np.arange(h)[:, None]
    m = (yy >= ys[None, :].astype(int)).astype(np.uint8) * 255
    return m


def tree(d, x, y, s, col):
    d.rectangle([x - 4 * s, y - 26 * s, x + 4 * s, y], fill=col)
    for r, dy in ((26, 34), (20, 52), (13, 66)):
        d.ellipse([x - r * s, y - dy * s - r * s * 0.8, x + r * s, y - dy * s + r * s * 0.8], fill=col)


def plate(path, mood="day", seed=7, sun=(1450, 330, 460), trees=(), rain=False, birds=False, w=W, h=H):
    """Ek painted background plate likhta hai aur numpy array deta hai."""
    top, bot = PALETTES[mood]
    img = _grad(top, bot, h, w) + _noise(seed, h, w)[:, :, None]
    if sun and mood != "night":
        yy, xx = np.mgrid[0:h, 0:w]
        r = np.sqrt((xx - sun[0]) ** 2 + (yy - sun[1]) ** 2)
        glow = np.clip(1 - r / sun[2], 0, 1)[:, :, None]
        img = img + glow * np.array([92, 64, 26])
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    for i, (by, col, rough) in enumerate(HILLS[mood]):
        mask = _hill_mask(h, w, by, rough, seed + i + 1)
        layer = np.zeros((h, w, 4), dtype=np.uint8)
        layer[:, :, 0], layer[:, :, 1], layer[:, :, 2] = col
        layer[:, :, 3] = mask
        base.alpha_composite(Image.fromarray(layer))
    d = ImageDraw.Draw(base)
    for t in trees:
        x, y, sc, col = t[0], t[1], t[2], tuple(t[3])
        tree(d, x, y, sc, col)
    d.rectangle([0, int(h * 0.82), w, h], fill=(*GROUND[mood], 255))
    if rain:
        r = _rng(seed + 9)
        for _ in range(240):
            x, y = int(r.integers(0, w)), int(r.integers(0, h))
            d.line([x, y, x - 3, y + 18], fill=(200, 210, 225, 70), width=1)
    if birds:
        r = _rng(seed + 11)
        for _ in range(7):
            x, y = int(r.integers(200, w - 200)), int(r.integers(160, 460))
            d.arc([x, y, x + 26, y + 14], 200, 340, fill=(60, 60, 70, 160), width=2)
    arr = np.asarray(base.convert("RGB")).astype(float) + _noise(seed + 3, h, w, 2, 6)[:, :, None]
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    im.save(path)
    return im
