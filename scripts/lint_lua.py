#!/usr/bin/env python3
"""Lightweight Lua checks for Kora resources (no third-party tools needed).

Usage: lint_lua.py <syntax|prints|strings> [--fail] [root]

syntax   luac -p on every .lua file (CfxLua backtick hashes, `+=` and `?.` are normalised first).
prints   raw print( outside .workspace/, test/ and tools/. Allow a line with `-- print-ok`, or list
         intentional console output in .workspace/test/print_allowlist.txt (or the older
         test/print_allowlist.txt) as `path[:reason]` (trailing / = folder).
strings  hard-coded player-facing text in notify calls (warning only, never fails).

Annotations are printed for GitHub Actions. Exit code is 1 only with --fail (or always for syntax).
"""
import os
import re
import shutil
import subprocess
import sys

SKIP_DIRS = {".git", ".workspace", "node_modules", "dist", "build", "test", "tests", "tools", "vendor", "upstream"}
SKIP_DIRS_SYNTAX = {".git", "node_modules"}


def lua_files(root, skip):
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in skip]
        for name in files:
            if name.endswith(".lua"):
                yield os.path.join(base, name)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def normalise_cfx(text):
    text = re.sub(r"`[^`\n]*`", "0", text)
    text = re.sub(r"\?([.\[])", r"\1", text)
    text = re.sub(
        r"^([ \t]*[A-Za-z_][\w.\[\]'\"]*)[ \t]*([+\-*/%])=", r"\1 = \1 \2 ", text, flags=re.M
    )
    return text


def syntax(root, fail):
    luac = shutil.which("luac5.4") or shutil.which("luac")
    if not luac:
        print("::error::luac not found")
        return 1
    bad = 0
    for path in lua_files(root, SKIP_DIRS_SYNTAX):
        proc = subprocess.run(
            [luac, "-p", "-"], input=normalise_cfx(read(path)).encode(), capture_output=True
        )
        if proc.returncode != 0:
            bad += 1
            msg = proc.stderr.decode(errors="replace").strip().splitlines()[0:1]
            rel = os.path.relpath(path, root)
            print(f"::error file={rel}::syntax error: {msg[0] if msg else 'unknown'}")
    print(f"syntax: {bad} file(s) with errors")
    return 1 if bad else 0


PRINT_RE = re.compile(r"^(?!\s*--).*(?<![\w.:])print\s*\(")


def load_allowlist(root):
    """.workspace/test/print_allowlist.txt (or test/print_allowlist.txt): one `path[:reason]` per line;
    a trailing / allows a folder."""
    allow = []
    for rel in ((".workspace", "test", "print_allowlist.txt"), ("test", "print_allowlist.txt")):
        try:
            text = read(os.path.join(root, *rel))
        except OSError:
            continue
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                allow.append(line.split(":", 1)[0].strip())
        break
    return allow


def prints(root, fail):
    count = 0
    allow = load_allowlist(root)
    for path in lua_files(root, SKIP_DIRS):
        rel = os.path.relpath(path, root)
        if re.search(r"(^|/)[^/]*(_test|\.test|test_)[^/]*\.lua$", rel):
            continue
        if any(rel == a or (a.endswith("/") and rel.startswith(a)) for a in allow):
            continue
        lines = read(path).splitlines()
        for lineno, line in enumerate(lines, 1):
            if "print-ok" in line or not PRINT_RE.match(line):
                continue
            count += 1
            level = "error" if fail else "warning"
            print(f"::{level} file={rel},line={lineno}::raw print(); use the kora_lib logger or Config debug")
    print(f"prints: {count} raw print() call(s)")
    return 1 if (count and fail) else 0


NOTIFY_RE = re.compile(
    r"[Nn]otify\w*\s*\(\s*\{[^{}]*?\b(?:title|description)\s*=\s*(['\"])([^'\"\n]*[A-Za-z]{3,}[^'\"\n]*)\1",
    re.S,
)


def strings(root, fail):
    count = 0
    for path in lua_files(root, SKIP_DIRS):
        text = read(path)
        rel = os.path.relpath(path, root)
        for m in NOTIFY_RE.finditer(text):
            count += 1
            line = text.count("\n", 0, m.start(2)) + 1
            print(f"::warning file={rel},line={line}::hard-coded notify text; move it to locales/en.lua")
    print(f"strings: {count} hard-coded notify string(s) (warn-only)")
    return 0


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fail = "--fail" in sys.argv
    if not args or args[0] not in ("syntax", "prints", "strings"):
        print(__doc__)
        return 2
    root = args[1] if len(args) > 1 else "."
    return {"syntax": syntax, "prints": prints, "strings": strings}[args[0]](root, fail)


if __name__ == "__main__":
    sys.exit(main())
