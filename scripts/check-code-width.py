#!/usr/bin/env python3
"""Fails when a line of a fenced code block on any page is over 80 columns.

Every page is read in an 80-column terminal's width: a command the reader
types is split with `\\` continuations, and machine output longer than that is
shown wrapped at column 80, as the terminal wraps it.

usage: check-code-width.py [content dir]   (docs/content by default)
"""

import pathlib
import sys

WIDTH = 80


def fences(lines):
    """Yields (line number, line) for every line inside a fenced block."""
    fence = None
    for number, line in enumerate(lines, 1):
        stripped = line.lstrip()
        if fence is None:
            if stripped.startswith("```") or stripped.startswith("~~~"):
                marker = stripped[:3]
                run = len(stripped) - len(stripped.lstrip(marker[0]))
                fence = (marker[0] * run, len(line) - len(stripped))
        elif stripped.startswith(fence[0]) and stripped.strip() == fence[0]:
            fence = None
        else:
            # A block inside a list item is indented with the item; the
            # indentation is the page's, not the block's.
            yield number, line[fence[1]:] if line[: fence[1]].isspace() else line


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "docs/content")
    bad = []
    for page in sorted(root.rglob("*.md")):
        lines = page.read_text(encoding="utf-8").split("\n")
        for number, line in fences(lines):
            if len(line) > WIDTH:
                bad.append(f"{page}:{number}: {len(line)} columns")
    for b in bad:
        print(b)
    if bad:
        print(f"{len(bad)} code-block lines are over {WIDTH} columns.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
