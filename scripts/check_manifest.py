#!/usr/bin/env python3
"""Kora resource hygiene check (fxmanifest.lua, LICENSE, README, debug flags).

Usage: check_manifest.py [--tag vX.Y.Z] [resource_dir]

Prints GitHub Actions annotations and exits 1 when an error is found.
Warnings never fail the run.
"""
import argparse
import glob
import os
import re
import sys

SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
errors = []
warnings = []


def err(path, msg):
    errors.append((path, msg))
    print(f"::error file={path}::{msg}")


def warn(path, msg):
    warnings.append((path, msg))
    print(f"::warning file={path}::{msg}")


def strip_comments(text):
    text = re.sub(r"--\[\[.*?\]\]", "", text, flags=re.S)
    return re.sub(r"--[^\n]*", "", text)


def single(text, key):
    m = re.search(rf"^\s*{key}\s*\(?\s*['\"]([^'\"]*)['\"]\s*\)?", text, flags=re.M)
    return m.group(1) if m else None


def block_strings(text, key):
    """Strings from `key 'x'`, `key { 'x', 'y' }` and `key('x')` declarations."""
    out = []
    for m in re.finditer(rf"^\s*{key}\s*(?:\(\s*)?(\{{.*?\}}|['\"][^'\"]*['\"])", text, flags=re.M | re.S):
        out.extend(re.findall(r"['\"]([^'\"]*)['\"]", m.group(1)))
    return out


def check_manifest(root, tag):
    manifest = os.path.join(root, "fxmanifest.lua")
    if not os.path.isfile(manifest):
        err("fxmanifest.lua", "fxmanifest.lua is missing")
        return
    with open(manifest, encoding="utf-8", errors="replace") as fh:
        text = strip_comments(fh.read())

    if single(text, "fx_version") != "cerulean":
        err("fxmanifest.lua", "fx_version must be 'cerulean'")
    if not (single(text, "game") or re.search(r"^\s*games\s*\{", text, flags=re.M)):
        err("fxmanifest.lua", "game 'gta5' (or games {}) is required")
    if single(text, "lua54") != "yes":
        err("fxmanifest.lua", "lua54 'yes' is required")
    version = single(text, "version")
    if not version:
        err("fxmanifest.lua", "version is required")
    elif not SEMVER.match(version):
        err("fxmanifest.lua", f"version '{version}' is not SemVer (X.Y.Z)")
    for key in ("name", "author", "description"):
        if not single(text, key):
            warn("fxmanifest.lua", f"{key} is missing")

    name = single(text, "name")
    deps = block_strings(text, "dependency") + block_strings(text, "dependencies")
    seen = set()
    for dep in deps:
        base = dep.split("/")[0]
        if name and base == name:
            err("fxmanifest.lua", f"resource depends on itself ({dep})")
        if dep in seen:
            warn("fxmanifest.lua", f"duplicate dependency '{dep}'")
        seen.add(dep)
    # kora_theme is a leaf: kora_lib depends on it, never the other way round.
    if name == "kora_theme" and "kora_lib" in seen:
        err("fxmanifest.lua", "kora_theme must not depend on kora_lib (dependency cycle)")

    ui_page = single(text, "ui_page")
    if ui_page and not ui_page.startswith(("nui://", "http")) and "@" not in ui_page[:1]:
        if not os.path.isfile(os.path.join(root, ui_page)):
            err("fxmanifest.lua", f"ui_page '{ui_page}' does not exist")

    # Plain (non-glob, non-@resource) script and file entries must exist.
    for key in ("shared_script", "shared_scripts", "client_script", "client_scripts",
                "server_script", "server_scripts", "files", "file"):
        for entry in block_strings(text, key):
            if entry.startswith("@") or entry.startswith("!") or any(c in entry for c in "*?[]"):
                continue
            if not os.path.exists(os.path.join(root, entry)):
                warn("fxmanifest.lua", f"{key} entry '{entry}' does not exist")

    if tag:
        wanted = tag[1:] if tag.startswith("v") else tag
        if version != wanted:
            err("fxmanifest.lua", f"manifest version '{version}' does not match tag '{tag}'")
        # version.txt: repo root first, then .workspace/ (both layouts accepted).
        for rel in ("version.txt", os.path.join(".workspace", "version.txt")):
            vfile = os.path.join(root, rel)
            if os.path.isfile(vfile):
                with open(vfile, encoding="utf-8") as fh:
                    if fh.read().strip() != wanted:
                        err(rel, f"{rel} does not match tag '{tag}'")
                break


def check_files(root):
    if not glob.glob(os.path.join(root, "LICENSE*")) and not glob.glob(os.path.join(root, "COPYING*")):
        err("LICENSE", "LICENSE file is missing")
    if not [f for f in os.listdir(root) if f.lower() == "readme.md"]:
        warn("README.md", "README.md is missing")


DEBUG_ON = re.compile(r"^\s*(?:Config\.)?[Dd]ebug\s*=\s*true\b")


def check_debug(root):
    for path in glob.glob(os.path.join(root, "**", "*.lua"), recursive=True):
        rel = os.path.relpath(path, root)
        if rel.split(os.sep)[0] in (".workspace", "test", "tests", "tools", "node_modules", ".git"):
            continue
        base = os.path.basename(path)
        if not re.search(r"config|settings", rel, flags=re.I) and base != "config.lua":
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            for lineno, line in enumerate(fh, 1):
                if DEBUG_ON.match(line):
                    err(rel, f"debug flag is on by default (line {lineno}); ship it as false")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", default="")
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    check_files(args.root)
    check_manifest(args.root, args.tag)
    check_debug(args.root)
    print(f"manifest check: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
