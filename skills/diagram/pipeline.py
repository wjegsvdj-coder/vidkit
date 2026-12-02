#!/usr/bin/env python3
"""Pipeline diagram: script -> voice -> visuals -> edit -> QA -> upload."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svg

STEPS = [("script", "10 beats"), ("voice", "-16 LUFS"), ("visuals", "plates+inserts"),
         ("edit", "captions+SFX"), ("QA", "6 frames"), ("upload", "18:30 IST")]


def build(out_path="docs/pipeline.svg"):
    w, h = 1200, 200
    parts = [svg.header(w, h), svg.defs()]
    bw, gap = 168, 22
    for i, (name, sub) in enumerate(STEPS):
        x = 24 + i * (bw + gap)
        parts.append(svg.box(x, 70, bw, 64, name, sub))
        if i:
            parts.append(svg.arrow(x - gap + 4, 102, x - 4, 102))
    parts.append('<text class="s" x="24" y="170">every step logs to films/&lt;slug&gt;/ACTION_LOG.md</text>')
    parts.append("</svg>")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8").write("".join(parts))
    return out_path


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else "docs/pipeline.svg"))
