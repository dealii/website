# -----------------------------------------------------------------------------
#
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception OR LGPL-2.1-or-later
# Copyright (C) 2012 - 2023 by the deal.II authors
#
# This file is part of the deal.II library.
#
# Detailed license information governing the source code and contributions
# can be found in LICENSE.md and CONTRIBUTING.md at the top level directory.
#
# -----------------------------------------------------------------------------

"""List the questions that the help pages answer."""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import markdown


def render_help_questions(config, page) -> str:
    """Return a Markdown list of the questions on the help pages."""
    directory = PurePosixPath(page.file.src_uri).parent
    sections = []
    for title, src_uri in _pages(config["nav"]):
        path = PurePosixPath(src_uri)
        # The page on getting help is not a collection of questions.
        if path.parent != directory or path.name == "getting-help.md":
            continue
        converter = markdown.Markdown(
            extensions=config["markdown_extensions"],
            extension_configs=config["mdx_configs"] or {},
        )
        converter.convert((Path(config["docs_dir"]) / path).read_text(encoding="utf-8"))
        questions = [
            f"- [{heading['html']}]({path.name}#{heading['id']})"
            for heading in _headings(converter.toc_tokens)
            if heading["level"] == 2
        ]
        sections.append(f"### {title}\n\n" + "\n".join(questions))
    return "\n\n".join(sections)


def _pages(nav):
    """Yield the title and the address of each menu entry that has a title."""
    for entry in nav:
        if isinstance(entry, dict):
            for title, target in entry.items():
                if isinstance(target, list):
                    yield from _pages(target)
                else:
                    yield title, target


def _headings(tokens):
    for token in tokens:
        yield token
        yield from _headings(token["children"])
