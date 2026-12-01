"""vidkit CLI: python -m vidkit build spec.json [--work DIR]"""
import argparse
import json
import os
import sys

from . import brain, edit


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vidkit", description="code-only Hindi story video builder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="spec.json se video banao")
    b.add_argument("spec")
    b.add_argument("--work", default=None)
    c = sub.add_parser("check", help="script/spec ko brain ke niyam par naapo")
    c.add_argument("spec")
    c.add_argument("--seconds", type=float, default=None)
    c.add_argument("--views", type=int, default=None)
    rm = sub.add_parser("remix", help="sirf audio dobara mix karo (studio chain)")
    rm.add_argument("spec")
    rm.add_argument("--work", default=None)
    sub.add_parser("brain", help="saare niyam ek nazar me")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        spec = json.load(open(a.spec, encoding="utf-8"))
        work = a.work or os.path.join(os.path.dirname(os.path.abspath(a.spec)), "work",
                                      spec.get("slug", "build"))
        print(json.dumps(edit.build(spec, work), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "check":
        spec = json.load(open(a.spec, encoding="utf-8"))
        scenes = spec.get("scenes", [])
        text = " ".join(s.get("narration", "") for s in scenes)
        secs = a.seconds or spec.get("seconds") or 1.0
        r = brain.check_script(text, secs, a.views)
        if scenes:
            first = scenes[0].get("narration", "")
            r["hook"] = brain.check_hook(first)
            r["shot_seconds"] = round(secs / max(len(scenes), 1), 2)
            r["pacing"] = brain.check_pacing(r["shot_seconds"])
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r["score"] >= 70 else 2
    if a.cmd == "remix":
        spec = json.load(open(a.spec, encoding="utf-8"))
        work = a.work or os.path.join(os.path.dirname(os.path.abspath(a.spec)), "work",
                                      spec.get("slug", "build"))
        print(json.dumps(edit.remix(spec, work), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "brain":
        print(json.dumps(brain.summary(), ensure_ascii=False, indent=1))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
