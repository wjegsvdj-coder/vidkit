#!/usr/bin/env python3
"""Story-beat diagram: har scene ka mood aur grade ek timeline par."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svg


def build(spec_path, out_path):
    spec = json.load(open(spec_path, encoding="utf-8"))
    scenes = spec["scenes"]
    w = max(1200, len(scenes) * 9)
    h = 300
    parts = [svg.header(w, h), svg.defs()]
    parts.append('<text class="t" x="24" y="28">'
                 + (spec.get("slug") or "story") + " — beat timeline</text>")
    step = (w - 60) / max(len(scenes), 1)
    for i, sc in enumerate(scenes):
        x = 30 + i * step
        mood = sc.get("mood") or ("insert:" + sc.get("insert", "?"))
        col = {"moon": "#3a4a6a", "fog": "#4a4a52", "dark": "#2a2a33", "night": "#2f3550"}.get(mood, "#4a3a2a")
        parts.append(f'<rect x="{x:.1f}" y="60" width="{max(step-1,2):.1f}" height="80" fill="{col}"/>')
        if sc.get("insert"):
            parts.append(f'<text class="s" x="{x:.1f}" y="152" font-size="9">{sc["insert"][:6]}</text>')
    parts.append(f'<text class="s" x="30" y="200">scenes: {len(scenes)} · '
                 f'fear beats · inserts close-up</text>')
    parts.append("</svg>")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8").write("".join(parts))
    return out_path


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "docs/beats.svg"))
