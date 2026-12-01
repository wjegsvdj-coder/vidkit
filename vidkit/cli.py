"""vidkit CLI: python -m vidkit build spec.json [--work DIR]"""
import argparse
import json
import os
import sys

from . import edit


def main(argv=None):
    ap = argparse.ArgumentParser(prog="vidkit", description="code-only Hindi story video builder")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="spec.json se video banao")
    b.add_argument("spec")
    b.add_argument("--work", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        spec = json.load(open(a.spec, encoding="utf-8"))
        work = a.work or os.path.join(os.path.dirname(os.path.abspath(a.spec)), "work",
                                      spec.get("slug", "build"))
        print(json.dumps(edit.build(spec, work), ensure_ascii=False, indent=1))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
