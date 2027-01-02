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

"""Latest news on the front page, taken from the news page."""

from __future__ import annotations

import posixpath
import re

from .config import ROOT, Config

_NEWS_PAGE = "about/news.md"
_COUNT = 5


def render_latest_news(cfg: Config) -> str:
    """Return the newest entries of the news page as a Markdown list."""
    text = (ROOT / "docs" / _NEWS_PAGE).read_text(encoding="utf-8")
    # An entry starts with its date at the beginning of a line.
    entries = re.split(r"^(?=\d{4}/\d{2}/\d{2}:)", text, flags=re.MULTILINE)[1 : _COUNT + 1]
    return "\n\n".join("- " + _relocate(entry.strip()).replace("\n", "\n  ") for entry in entries)


def _relocate(entry: str) -> str:
    """Make links to other pages relative to the front page."""
    directory = posixpath.dirname(_NEWS_PAGE)
    return re.sub(
        r"\]\((?![a-z]+:|[/#])([^)]+)\)",
        lambda match: f"]({posixpath.normpath(posixpath.join(directory, match[1]))})",
        entry,
    )
