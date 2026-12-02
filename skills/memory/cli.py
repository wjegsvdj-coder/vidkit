#!/usr/bin/env python3
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import store


def main():
    ap = argparse.ArgumentParser(prog="vidkit-memory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("remember")
    r.add_argument("text")
    r.add_argument("--tag", default="general")
    r.add_argument("--supersedes", type=int)
    q = sub.add_parser("recall")
    q.add_argument("--tag")
    q.add_argument("--all", action="store_true")
    f = sub.add_parser("forget")
    f.add_argument("id", type=int)
    a = ap.parse_args()

    if a.cmd == "remember":
        print(store.remember(a.text, a.tag, a.supersedes))
    elif a.cmd == "recall":
        for row in store.recall(a.tag, live_only=not a.all):
            print(f"{row[0]:4d} [{row[2]}] {row[1]}")
    else:
        store.forget(a.id)
        print("forgotten", a.id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
