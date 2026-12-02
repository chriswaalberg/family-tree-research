#!/usr/bin/env python3
"""Copy viewer/live-core.js (the live engine shared by the viewer and the Workshop) into index.html and live.html, between
the markers "/* ===== LIVE CORE" and "/* ===== /LIVE CORE ===== */". --check: only say whether they are in step (exit 1 if not).
Run from the repo: python3 -I tools/sync_core.py"""
import os
import sys

V = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plugins", "family-tree-research", "skills", "family-tree", "viewer")
START, END = "/* ===== LIVE CORE", "/* ===== /LIVE CORE ===== */"


def main():
    check = "--check" in sys.argv[1:]
    with open(os.path.join(V, "live-core.js"), encoding="utf-8") as fh:
        core = fh.read().strip()
    bad = 0
    for name in ("index.html", "live.html"):
        f = os.path.join(V, name)
        with open(f, encoding="utf-8") as fh:
            s = fh.read()
        a, b = s.find(START), s.find(END)
        if a < 0 or b < a:
            sys.exit(f"{name}: no LIVE CORE markers")
        new = s[:a] + core + s[b + len(END):]
        if new != s:
            bad += 1
            if check:
                print(f"{name}: LIVE CORE differs from live-core.js (run tools/sync_core.py)")
            else:
                with open(f, "w", encoding="utf-8") as fh:
                    fh.write(new)
                print(f"{name}: LIVE CORE updated")
    if check and bad:
        sys.exit(1)
    if check:
        print("LIVE CORE in step")


if __name__ == "__main__":
    main()
