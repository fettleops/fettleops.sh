#!/usr/bin/env python3
"""Fails when a page's synopsis differs from the forms fettle prints.

The page's first fenced code block after its `## Synopsis` heading lists
every form of every command, one a line; a form too long for 80 columns
carries on in lines indented four spaces. Joined again, the forms must be
exactly the lines of the forms file, fettle's tests/golden/synopsis.txt,
which fettle's own tests hold equal to what `fettle --help` prints.

usage: check-synopsis.py <page.md> <synopsis.txt>
"""

import pathlib
import sys


def synopsis(page):
    """The forms of the page's synopsis block, continuation lines joined."""
    lines = page.read_text(encoding="utf-8").split("\n")
    at = lines.index("## Synopsis")
    start = next(i for i in range(at, len(lines)) if lines[i].startswith("```"))
    end = lines.index("```", start + 1)
    forms = []
    for line in lines[start + 1 : end]:
        if line.startswith("    ") and forms:
            forms[-1] += " " + line.strip()
        else:
            forms.append(line)
    return forms


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    page, golden = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    shown = synopsis(page)
    wanted = [l for l in golden.read_text(encoding="utf-8").split("\n") if l]
    problems = [f"{page}: the synopsis lacks `{f}`" for f in wanted if f not in shown]
    problems += [f"{page}: the synopsis has `{f}`, which fettle does not print" for f in shown if f not in wanted]
    if not problems and shown != wanted:
        problems.append(f"{page}: the synopsis lists the forms in another order than fettle prints them")
    for p in problems:
        print(p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
