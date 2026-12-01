#!/usr/bin/env python3
# vidkit: Devanagari caption renderer (HarfBuzz + FreeType)
"""Devanagari-capable caption renderer: HarfBuzz shaping + FreeType rasterising.

Produces transparent RGBA PNGs that ffmpeg overlays on video, so Hindi text keeps
correct matras/conjuncts (libass in these static builds is unreliable for Indic scripts).
"""
import numpy as np
from PIL import Image
import freetype
import uharfbuzz as hb


class Shaper:
    def __init__(self, font_path, px):
        self.px = px
        self.data = open(font_path, "rb").read()
        self.face = hb.Face(hb.Blob(self.data))
        self.hbfont = hb.Font(self.face)
        self.upem = self.face.upem
        self.hbfont.scale = (self.upem, self.upem)
        self.ft = freetype.Face(font_path)
        self.ft.set_pixel_sizes(0, px)

    def _run(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": True})
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    def width(self, text):
        scale = self.px / self.upem
        return sum(p.x_advance for _, p in self._run(text)) * scale

    def wrap(self, text, max_w):
        words = text.split()
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if self.width(trial) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def mask(self, text, w, h, offset_x=0, baseline=None):
        """Render shaped text into a float mask of size (h, w)."""
        scale = self.px / self.upem
        baseline = baseline if baseline is not None else int(self.px * 0.92)
        out = np.zeros((h, w), dtype=np.float32)
        x = float(offset_x)
        for info, pos in self._run(text):
            gid = info.codepoint
            self.ft.load_glyph(gid, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
            bmp = self.ft.glyph.bitmap
            if bmp.width and bmp.rows:
                arr = np.array(bmp.buffer, dtype=np.uint8).reshape(bmp.rows, bmp.width)
                arr = arr.astype(np.float32) / 255.0
                gx = int(round(x + pos.x_offset * scale)) + self.ft.glyph.bitmap_left
                gy = baseline - int(round(self.ft.glyph.bitmap_top))
                x0, y0 = max(0, gx), max(0, gy)
                x1 = min(w, gx + bmp.width)
                y1 = min(h, gy + bmp.rows)
                if x1 > x0 and y1 > y0:
                    sub = arr[y0 - gy:y1 - gy, x0 - gx:x1 - gx]
                    np.maximum(out[y0:y1, x0:x1], sub, out=out[y0:y1, x0:x1])
            x += pos.x_advance * scale
        return out


def _dilate(mask, r):
    out = mask.copy()
    for _ in range(r):
        m = out.copy()
        out[1:, :] = np.maximum(out[1:, :], m[:-1, :])
        out[:-1, :] = np.maximum(out[:-1, :], m[1:, :])
        m = out.copy()
        out[:, 1:] = np.maximum(out[:, 1:], m[:, :-1])
        out[:, :-1] = np.maximum(out[:, :-1], m[:, 1:])
    return out


def render_caption(text, font_path, px=62, max_w=920, fill=(255, 255, 255),
                   stroke=(25, 20, 20), stroke_px=None, align="center", line_gap=1.22):
    sh = Shaper(font_path, px)
    lines = sh.wrap(text, max_w)
    stroke_px = stroke_px if stroke_px is not None else max(3, px // 12)
    line_h = int(px * line_gap)
    pad = stroke_px * 2 + 6
    w = max_w
    h = line_h * len(lines) + pad * 2
    canvas = np.zeros((h, w, 4), dtype=np.float32)
    base = pad + int(px * 0.92) + stroke_px
    for i, line in enumerate(lines):
        lw = sh.width(line)
        ox = (w - lw) / 2 if align == "center" else 0
        m = sh.mask(line, w, h, offset_x=ox, baseline=base + i * line_h)
        canvas[..., 3] = np.maximum(canvas[..., 3], m)

    alpha = canvas[..., 3]
    ring = np.clip(_dilate(alpha, stroke_px) - alpha, 0, 1)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        rgb[..., c] = ring * (stroke[c] / 255.0) + alpha * (fill[c] / 255.0)
    rgb = np.clip(rgb, 0, 1)
    out = np.concatenate([rgb * 255, np.clip(alpha + ring, 0, 1)[..., None] * 255], axis=2)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


if __name__ == "__main__":
    import sys
    img = render_caption(" ".join(sys.argv[2:]) or "सच बोलना सबसे आसान है", sys.argv[1])
    img.save("/tmp/cap_test.png")
    print("saved /tmp/cap_test.png", img.size)
