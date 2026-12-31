# -----------------------------------------------------------------------------
#
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception OR LGPL-2.1-or-later
# Copyright (C) 2026 by the deal.II authors
#
# This file is part of the deal.II library.
#
# Detailed license information governing the source code and contributions
# can be found in LICENSE.md and CONTRIBUTING.md at the top level directory.
#
# -----------------------------------------------------------------------------

"""Print a Markdown summary of what changed between two website builds."""

import difflib
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

BLOCKS = {"br", "dd", "div", "dt", "figcaption", "figure", "li", "p", "pre", "table", "tr", "ul", "ol"}
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
HIDDEN = {"script", "style", "svg"}
FENCE = "`" * 10
MAX_LENGTH = 250_000  # GitHub drops summaries above 1 MiB


class ArticleText(HTMLParser):
    """Collect the text, links, and images of the <article> of a page."""

    def __init__(self) -> None:
        super().__init__()
        self.text = ""
        self.article = self.hidden = 0
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.article += tag == "article"
        self.hidden += tag in HIDDEN
        if not self.article:
            return
        if tag in BLOCKS | HEADINGS:
            self.text += "\n"
        if tag in HEADINGS:
            self.text += "#" * int(tag[1]) + " "
        elif tag == "li":
            self.text += "- "
        elif tag == "a":
            self.links.append(values.get("href") or "")
        elif tag == "img":
            self.text += f"[image {values.get('src')}]"

    def handle_endtag(self, tag: str) -> None:
        if self.article and tag == "a" and self.links:
            self.text += f" <{self.links.pop()}>"
        elif self.article and tag in BLOCKS | HEADINGS:
            self.text += "\n"
        self.article -= tag == "article"
        self.hidden -= tag in HIDDEN

    def handle_data(self, data: str) -> None:
        if self.article and not self.hidden:
            self.text += data


def article_lines(html: str) -> list[str]:
    parser = ArticleText()
    parser.feed(html)
    lines = (" ".join(line.split()) for line in parser.text.splitlines())
    return [line for line in lines if line]


def diff_block(text: str) -> str:
    if len(text) > MAX_LENGTH:
        text = text[:MAX_LENGTH] + "\n[truncated]"
    return f"{FENCE}diff\n{text}\n{FENCE}\n"


def main() -> None:
    old, new = map(Path, sys.argv[1:])
    old_files, new_files = ({str(p.relative_to(d)) for p in d.rglob("*") if p.is_file()} for d in (old, new))
    changed = [f for f in sorted(old_files & new_files) if (old / f).read_bytes() != (new / f).read_bytes()]

    print("# Changes to the website\n")
    if old_files == new_files and not changed:
        print("None: both builds are identical.")
        return

    files = [f"- added `{f}`" for f in sorted(new_files - old_files)]
    files += [f"- removed `{f}`" for f in sorted(old_files - new_files)]
    files += [f"- modified `{f}`" for f in changed if not f.endswith(".html")]
    if files:
        print("## Files\n", *files, "", sep="\n")

    text = []
    hunks = defaultdict(set)  # HTML change -> pages with this change
    for page in sorted(old_files | new_files):
        if not page.endswith(".html") or page in old_files & new_files and page not in changed:
            continue
        before, after = ((d / page).read_text("utf-8") if (d / page).exists() else "" for d in (old, new))
        text += difflib.unified_diff(article_lines(before), article_lines(after), page, page, lineterm="")
        if page in changed:
            diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=""))[2:]
            for hunk in "\n".join(diff).split("\n@@ "):
                hunks[hunk.partition("\n")[2]].add(page)

    if text:
        print("## Page text\n", diff_block("\n".join(text)), sep="\n")
    if hunks:
        print("## HTML\n\nIdentical changes are listed once.\n\n<details><summary>Show</summary>\n")
        lines = []
        for hunk, pages in sorted(hunks.items(), key=lambda item: -len(item[1])):
            lines += [f"@@ {f'{len(pages)} pages' if len(pages) > 1 else min(pages)} @@", hunk]
        print(diff_block("\n".join(lines)))
        print("</details>")


if __name__ == "__main__":
    main()
