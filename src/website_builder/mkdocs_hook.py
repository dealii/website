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

"""
MkDocs build hooks for injecting the publication list and release history
and linking external asset trees into the rendered site directory.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from website_builder.config import atomic_symlink, load_config
from website_builder.publications import get_publications_fragment
from website_builder.releases import get_release_history_fragment

PUBLICATIONS_MARKER = "<!-- PUBLICATIONS_LIST -->"
RELEASE_HISTORY_MARKER = "<!-- RELEASE_HISTORY -->"


def on_page_markdown(markdown: str, page: Any, config: Any, files: Any) -> str:
    """
    Replace PUBLICATIONS_MARKER in any Markdown source with the cached or
    freshly generated publication list fragment, and RELEASE_HISTORY_MARKER
    with the release history generated from the deal.II release tags. Pages
    without a marker are returned unchanged.
    """
    if PUBLICATIONS_MARKER in markdown:
        markdown = markdown.replace(PUBLICATIONS_MARKER, get_publications_fragment(load_config()))
    if RELEASE_HISTORY_MARKER in markdown:
        markdown = markdown.replace(RELEASE_HISTORY_MARKER, get_release_history_fragment(load_config()))
    return markdown


def on_post_build(config: Any, **kwargs: Any) -> None:
    """
    Populate the built site directory with symlinks to documentation
    versions, local MathJax, the large_assets tree (including top-level
    shortcuts for release preprints, workshops, reports, images, and logos),
    and the build log when present.
    """
    cfg = load_config()
    site_dir = Path(config["site_dir"]).resolve()

    doc_dir = cfg.path("documentation", "output_dir")
    if doc_dir.is_dir():
        for entry in sorted(doc_dir.iterdir()):
            if not entry.name.startswith(".") and (entry.is_dir() or entry.is_symlink()):
                atomic_symlink(entry, site_dir / entry.name)

    mathjax_dir = cfg.path("documentation", "mathjax_dir")
    if (mathjax_dir / "MathJax.js").is_file():
        atomic_symlink(mathjax_dir, site_dir / "mathjax")

    la = site_dir / "large_assets"
    if la.is_dir():
        for pdf in sorted((la / "release-papers").glob("*.pdf")) if (la / "release-papers").is_dir() else ():
            atomic_symlink(Path("large_assets") / "release-papers" / pdf.name, site_dir / pdf.name)
        for ws in sorted((la / "workshops").glob("workshop-*")) if (la / "workshops").is_dir() else ():
            if ws.is_dir():
                atomic_symlink(Path("large_assets") / "workshops" / ws.name, site_dir / ws.name)
        for folder in ("reports", "images", "logo"):
            if (la / folder).is_dir():
                atomic_symlink(Path("large_assets") / folder, site_dir / folder)

    build_log = cfg.path("site", "build_log")
    if build_log.is_file():
        atomic_symlink(build_log, site_dir / "website-build.log")
