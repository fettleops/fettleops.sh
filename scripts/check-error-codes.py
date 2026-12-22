#!/usr/bin/env python3
"""Fails when the error index differs from the codes fettle can print.

The page has an entry for each code, headed `### E0207: <title> {#e0207}`.
The codes and titles must be exactly those of the codes file, fettle's
tests/golden/codes.txt (`E0207 <title>`, one a line), which fettle's own
tests hold equal to the codes in its source.

usage: check-error-codes.py <errors.md> <codes.txt>
"""

import pathlib
import re
import sys

HEADING = re.compile(r"### ([A-Z]\d{4}): (.+?) \{#(\S+)\}")


def outside_code(text):
    """The numbered lines that are not in a fenced code block."""
    fence = None
    for number, line in enumerate(text.split("\n"), 1):
        mark = re.match(r"\s*(`{3,}|~{3,})", line)
        if fence is None and mark:
            fence = mark[1]
        elif fence is not None and line.strip() == fence:
            fence = None
        elif fence is None:
            yield number, line


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    page, golden = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    wanted = dict(
        line.split(" ", 1) for line in golden.read_text(encoding="utf-8").split("\n") if line
    )
    entries, problems = {}, []
    for number, line in outside_code(page.read_text(encoding="utf-8")):
        if not re.match(r"#+ *[A-Z]\d{4}\b", line):
            continue
        entry = HEADING.fullmatch(line)
        if not entry:
            problems.append(f"{page}:{number}: write the heading as `### E0207: <title> {{#e0207}}`")
            continue
        code, title, anchor = entry.groups()
        if code in entries:
            problems.append(f"{page}:{number}: {code} has a second entry")
        if anchor != code.lower():
            problems.append(f"{page}:{number}: the anchor of {code} is `{{#{code.lower()}}}`, not `{{#{anchor}}}`")
        entries[code] = title
        if code not in wanted:
            problems.append(f"{page}:{number}: fettle has no {code}: remove its entry, and any link to it")
        elif title != wanted[code]:
            problems.append(f"{page}:{number}: fettle's title of {code} is `{wanted[code]}`, not `{title}`")
    for code, title in wanted.items():
        if code not in entries:
            problems.append(
                f"{page}: no entry for {code}. Under the `##` heading of its subject, in the order of the\n"
                f"  codes, add the heading\n"
                f"    ### {code}: {title} {{#{code.lower()}}}\n"
                f"  then what the code means and how to put it right, and, where it helps, the shortest\n"
                f"  program that gives it and the message `fettle check` prints for that program."
            )
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
