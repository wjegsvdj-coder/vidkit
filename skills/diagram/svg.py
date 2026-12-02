"""Minimal SVG drawing helpers — no fonts, no dependencies, opens anywhere."""
from xml.sax.saxutils import escape

W, H = 1200, 260


def header(w, h):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">'
            f'<rect width="{w}" height="{h}" fill="#12100e"/>'
            f'<style>text{{font-family:sans-serif;fill:#e8e0d4}}'
            f'.t{{font-size:15px}}.s{{font-size:12px;fill:#a89f92}}</style>')


def box(x, y, w, h, label, sub="", fill="#241f1a", stroke="#c2703a"):
    out = (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
           f'stroke="{stroke}" stroke-width="1.5"/>')
    out += f'<text class="t" x="{x + w/2}" y="{y + h/2 - 2}" text-anchor="middle">{escape(label)}</text>'
    if sub:
        out += f'<text class="s" x="{x + w/2}" y="{y + h/2 + 16}" text-anchor="middle">{escape(sub)}</text>'
    return out


def arrow(x1, y1, x2, y2, colour="#c2703a"):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{colour}" '
            f'stroke-width="1.5" marker-end="url(#a)"/>')


def defs():
    return ('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" '
            'markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#c2703a"/>'
            '</marker></defs>')
