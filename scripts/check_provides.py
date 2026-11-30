#!/usr/bin/env python3
"""Fail when two fxmanifest.lua files under the given roots `provide` the same name.

Usage: check_provides.py [root ...]   (default: .)
With the reusable CI this guards a single resource; run it over a full server `resources/`
folder to find cross-resource conflicts (for example two resources providing 'qb-core').
"""
import os
import re
import sys

PROVIDE = re.compile(r"^\s*provide\s*\(?\s*['\"]([^'\"]+)['\"]", re.M)


def main():
    roots = sys.argv[1:] or ["."]
    seen = {}
    for root in roots:
        for base, dirs, files in os.walk(root):
            dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
            if "fxmanifest.lua" not in files:
                continue
            path = os.path.join(base, "fxmanifest.lua")
            with open(path, encoding="utf-8", errors="replace") as fh:
                text = re.sub(r"--[^\n]*", "", fh.read())
            for name in PROVIDE.findall(text):
                seen.setdefault(name, []).append(path)
    bad = {k: v for k, v in seen.items() if len(v) > 1}
    for name, paths in bad.items():
        print(f"::error::'{name}' is provided by more than one manifest: {', '.join(paths)}")
    print(f"provides: {len(seen)} name(s), {len(bad)} conflict(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
