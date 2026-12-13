#!/usr/bin/env python3
"""Fails when a page's quoted file differs from the file it quotes.

A page quotes a file of a fettle example by a marker line just before a
fenced code block:

    <!-- file: roles/base.fettle -->
    ```fettle
    ...the file, verbatim...
    ```

The block must equal the file in the example directory exactly, and every
file of the example must be quoted, except those named with --unquoted.

usage: check-quoted-files.py <page.md> <example dir> [--unquoted file ...]
"""

import pathlib
import re
import sys

MARKER = re.compile(r"^<!-- file: (\S+) -->$")


def quoted(page):
    """Yields (marker line number, file name, block text) for each marker."""
    lines = page.read_text(encoding="utf-8").split("\n")
    i = 0
    while i < len(lines):
        m = MARKER.match(lines[i])
        if not m:
            i += 1
            continue
        at = i + 1
        if at >= len(lines) or not lines[at].startswith("```"):
            yield at, m.group(1), None
            i = at
            continue
        fence = lines[at][: len(lines[at]) - len(lines[at].lstrip("`"))]
        end = at + 1
        while end < len(lines) and lines[end] != fence:
            end += 1
        yield at, m.group(1), "\n".join(lines[at + 1 : end]) + "\n"
        i = end + 1


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    page, root = pathlib.Path(args[0]), pathlib.Path(args[1])
    unquoted = set(args[3:]) if len(args) > 2 and args[2] == "--unquoted" else set()
    problems = []
    seen = set()
    for line, name, block in quoted(page):
        if block is None:
            problems.append(f"{page}:{line}: the marker for {name} has no code block under it")
            continue
        if name in seen:
            problems.append(f"{page}:{line}: {name} is quoted twice")
        seen.add(name)
        source = root / name
        if not source.is_file():
            problems.append(f"{page}:{line}: {name} is not a file of {root}")
            continue
        text = source.read_text(encoding="utf-8")
        if block != text:
            a, b = block.split("\n"), text.split("\n")
            n = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
            problems.append(
                f"{page}:{line + 1 + n}: differs from {name}:{n + 1}\n"
                f"  page: {a[n] if n < len(a) else '(end)'}\n"
                f"  file: {b[n] if n < len(b) else '(end)'}"
            )
    files = {
        p.relative_to(root).as_posix()
        for p in root.rglob("*")
        if p.is_file() and not any(part.startswith(".") for part in p.relative_to(root).parts)
    }
    for name in sorted(files - seen - unquoted):
        problems.append(f"{page}: {name} is a file of the example the page does not quote")
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
