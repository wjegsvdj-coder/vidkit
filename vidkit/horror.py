"""Horror pack: raat, dhundh, chaand, sookhe ped, parchhai, flicker.

Sab code se banta hai (numpy + PIL), koi AI image nahi.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import scenes

MOODS = {
    "moon":  ((10, 14, 30), (52, 58, 82)),
    "fog":   ((18, 22, 34), (86, 90, 98)),
    "dark":  ((6, 8, 14), (26, 28, 36)),
}


def _add_mood():
    for k, v in MOODS.items():
        scenes.PALETTES.setdefault(k, v)
        scenes.HILLS.setdefault(k, [(700, (26, 28, 38), 62), (830, (16, 18, 26), 40)])
        scenes.GROUND.setdefault(k, (22, 24, 30))


_add_mood()


def dead_tree(d: ImageDraw.ImageDraw, x, y, s, col=(16, 16, 20), depth=3, seed=1):
    """Sookha ped — teen level ki daaliyan."""
    r = np.random.default_rng(seed)

    def branch(x0, y0, ang, length, w, dep):
        x1 = x0 + np.cos(ang) * length
        y1 = y0 - np.sin(ang) * length
        d.line([x0, y0, x1, y1], fill=col, width=max(1, int(w)))
        if dep <= 0:
            return
        for k in range(2):
            branch(x1, y1, ang + r.normal(0, 0.42) + (0.42 if k else -0.42),
                   length * r.uniform(0.58, 0.74), max(1, w * 0.62), dep - 1)

    branch(x, y, np.pi / 2 + r.normal(0, 0.08), 70 * s, max(2, 7 * s), depth)


def fog(img: Image.Image, density=0.55, seed=5, height=0.62):
    """Dhundh ki teh — neeche se upar."""
    w, h = img.size
    r = np.random.default_rng(seed)
    base = r.normal(0, 1, (h // 12 + 2, w // 12 + 2))
    base = (base - base.min()) / (np.ptp(base) + 1e-6)
    fog_map = np.array(Image.fromarray((base * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(float) / 255.0
    grad = np.clip((np.arange(h)[:, None] / h - (1 - height)) / height, 0, 1)
    alpha = (fog_map * grad * density * 255).astype(np.uint8)
    layer = np.zeros((h, w, 4), dtype=np.uint8)
    layer[:, :, 0], layer[:, :, 1], layer[:, :, 2] = 196, 202, 214
    layer[:, :, 3] = alpha
    out = img.convert("RGBA")
    out.alpha_composite(Image.fromarray(layer).filter(ImageFilter.GaussianBlur(6)))
    return out.convert("RGB")


def moon(img: Image.Image, x=1500, y=280, r=90):
    """Thanda chaand + uski roshni."""
    w, h = img.size
    arr = np.asarray(img).astype(float)
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - x) ** 2 + (yy - y) ** 2)
    glow = np.clip(1 - dist / (r * 6), 0, 1) ** 2
    arr += glow[:, :, None] * np.array([70, 84, 118])
    disc = np.clip(1 - dist / r, 0, 1)
    arr += disc[:, :, None] * np.array([120, 132, 150])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def silhouette(d: ImageDraw.ImageDraw, x, y, h, col=(8, 8, 12), eyes=True, glow=(190, 210, 230)):
    """Kaali parchhai, halki roshni kinare par."""
    s = h / 100.0
    d.ellipse([x - 24 * s, y - 4 * s, x + 24 * s, y + 4 * s], fill=(6, 6, 10))
    d.polygon([(x - 14 * s, y - 80 * s), (x + 14 * s, y - 80 * s), (x + 19 * s, y), (x - 19 * s, y)], fill=col)
    d.ellipse([x - 10 * s, y - 100 * s, x + 10 * s, y - 80 * s], fill=col)
    if eyes:
        for ex in (x - 3.4 * s, x + 3.4 * s):
            d.ellipse([ex - 1.2 * s, y - 93 * s, ex + 1.2 * s, y - 90.5 * s], fill=glow)


def scare_frame(im: Image.Image, amount=0.35, seed=2):
    """Ek jhatka frame — chehra frame ke andar."""
    w, h = im.size
    r = np.random.default_rng(seed)
    arr = np.asarray(im).astype(float)
    arr = 255 * (arr / 255) ** (1 + amount)          # contrast
    arr *= 1 - 0.25 * amount
    arr += r.normal(0, 8 * amount, arr.shape)        # grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def building(im, x=1024, w=760, h=430, wall=(58, 54, 58), door=(18, 16, 18), win=(196, 170, 110)):
    """Dharamshala / haveli jaisa simple dhancha — raat me sirf silhoutte."""
    d = ImageDraw.Draw(im)
    top = im.height - h
    d.rectangle([x - w // 2, top, x + w // 2, im.height], fill=wall)
    d.rectangle([x - 40, im.height - h // 2 - 40, x + 40, im.height], fill=door)
    for wx in (-260, 250):
        d.rectangle([x + wx - 40, top + 90, x + wx + 40, top + 150], fill=win)
    d.line([(x - w // 2, top), (x + w // 2, top)], fill=(24, 22, 26), width=8)
    return im


def plate(path, mood="moon", seed=11, trees=(), figures=(), fog_density=0.55,
          moon_at=(1500, 280, 90), building_spec=None):
    im = scenes.plate(path, mood=mood, seed=seed, sun=None, trees=())
    if moon_at:
        im = moon(im, *moon_at)
    d = ImageDraw.Draw(im)
    for t in trees:
        dead_tree(d, t[0], t[1], t[2], tuple(t[3]) if len(t) > 3 else (16, 16, 20), seed=int(t[0]))
    for f in figures:
        silhouette(d, f[0], f[1], f[2], eyes=f[3] if len(f) > 3 else True)
    if building_spec:
        im = building(im, **building_spec)
    im = fog(im, density=fog_density, seed=seed + 3)
    im.save(path)
    return im
