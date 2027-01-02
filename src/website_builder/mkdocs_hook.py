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

"""MkDocs hooks that add the generated pages and external trees to the website."""

from __future__ import annotations

import re
from pathlib import Path

from website_builder.config import load_config
from website_builder.downloads import generate_downloads
from website_builder.github import count_stars
from website_builder.help import render_help_questions
from website_builder.manuals import add_header, menu_entries
from website_builder.news import render_latest_news
from website_builder.publications import render_publications
from website_builder.releases import list_releases, render_release_history
from website_builder.site import external_trees
from website_builder.utils import atomic_symlink
from website_builder.videos import render_video_timeline

# The manuals that get the header of the website. Others keep the look of their release.
_MANUALS = ("current", "developer")
_menu: list[tuple[str, str]] = []

_GENERATED = {
    "<!-- PUBLICATIONS_LIST -->": render_publications,
    "<!-- RELEASE_HISTORY -->": render_release_history,
    "<!-- LATEST_NEWS -->": render_latest_news,
}

# Root-relative links into the trees that a build may lack; see external_trees().
_EXTERNAL_LINK = re.compile(
    r'\b(href|src)="/(large_assets|reports|images|logo|workshop-\d+|deal\d+-preprint\.pdf'
    r'|current|developer|\d+\.\d+\.\d+|mathjax|downloads)(?=[/"#?])'
)


def on_config(config, **kwargs) -> None:
    """Set what the header shows next to the link to GitHub."""
    releases = list_releases(load_config())
    config["extra"]["release"] = str(releases[-1]) if releases else None
    config["extra"]["stars"] = count_stars(config["repo_name"])


def on_nav(nav, **kwargs) -> None:
    _menu[:] = menu_entries(nav)


def on_page_markdown(markdown: str, page, config, **kwargs) -> str:
    """Replace the markers of generated content."""
    if "<!-- HELP_QUESTIONS -->" in markdown:
        markdown = markdown.replace("<!-- HELP_QUESTIONS -->", render_help_questions(config, page))
    for marker, render in _GENERATED.items():
        if marker in markdown:
            markdown = markdown.replace(marker, render(load_config()))
    return markdown


def on_page_content(html: str, **kwargs) -> str:
    """Insert the timeline, whose nested HTML elements Markdown would change."""
    marker = "<!-- VIDEO_TIMELINE -->"
    if marker in html:
        html = html.replace(marker, render_video_timeline())
    return html


def on_post_build(config, **kwargs) -> None:
    """
    Add the external trees to the website, generate the downloads index, and
    point links into trees that are not available at the public website.
    """
    cfg = load_config()
    site_dir = Path(config["site_dir"])
    trees = external_trees(cfg)
    tarballs_dir = cfg.tarballs_dir()
    fallback_url = cfg["site"]["fallback_url"].rstrip("/")

    def redirect(match: re.Match[str]) -> str:
        attribute, tree = match.groups()
        available = tree in trees or (tree == "downloads" and tarballs_dir)
        return match[0] if available else f'{attribute}="{fallback_url}/{tree}'

    count = 0
    for page in site_dir.rglob("*.html"):
        html = page.read_text(encoding="utf-8")
        redirected = _EXTERNAL_LINK.sub(redirect, html)
        if redirected != html:
            count += 1
            page.write_text(redirected, encoding="utf-8")
    if count:
        print(f"-- {count} pages link to {fallback_url} for trees that are not available locally")

    for name, path in trees.items():
        if name in _MANUALS and (path / "doxygen" / "deal.II").is_dir():
            add_header(path.resolve(), site_dir / name, name, _menu, config["repo_url"], config["extra"])
        else:
            atomic_symlink(path, site_dir / name)
    if tarballs_dir:
        generate_downloads(tarballs_dir, site_dir / "downloads")
    build_log = cfg.path("site", "build_log")
    if build_log.is_file():
        atomic_symlink(build_log, site_dir / "website-build.log")
