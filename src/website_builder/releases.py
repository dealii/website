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

"""Release history page, generated from the vX.Y.Z tags of the deal.II repository."""

from __future__ import annotations

import re
from typing import NamedTuple

from .config import Config
from .utils import git

_GITHUB_URL = "https://github.com/dealii/dealii/releases/tag/v"
_PLACEHOLDER = """\
!!! info "Release history not available"
    This page is generated from the tags of
    [dealii/dealii](https://github.com/dealii/dealii). Run `make setup` and
    enable the documentation builder to clone it.
"""


class Release(NamedTuple):
    version: tuple[int, ...]
    date: str

    def __str__(self) -> str:
        return ".".join(map(str, self.version))

    @property
    def link(self) -> str:
        return f"[{self}]({_GITHUB_URL}{self}) ({self.date})"


def _parse_version(text: str) -> tuple[int, ...] | None:
    """Parse a strict X.Y.Z version; anything else, such as X.Y.Z-rc1, gives None."""
    return tuple(map(int, text.split("."))) if re.fullmatch(r"\d+\.\d+\.\d+", text) else None


def list_releases(cfg: Config) -> list[Release]:
    """
    Return all releases tagged in the deal.II checkout, oldest first, or an
    empty list if documentation is disabled or the checkout is missing. Dates
    are those of the tagged commits: the 8.0 and 8.1 tags were created later.
    """
    dealii = cfg.path("documentation", "dealii_path")
    if not cfg["documentation"]["enabled"] or not dealii.is_dir():
        return []
    # The first date is set for annotated tags, the second for lightweight ones.
    fmt = "%(refname:strip=2) %(*committerdate:short)%(committerdate:short)"
    tags = git(dealii, "for-each-ref", f"--format={fmt}", "refs/tags/v*")
    pairs = (line.split() for line in tags.splitlines())
    return sorted(Release(version, date) for tag, date in pairs if (version := _parse_version(tag[1:])))


def _render_series(releases: list[Release], documented: list[tuple[int, ...]], is_current: bool) -> str:
    """Render the list item of one X.Y series."""
    *earlier, latest = releases
    lines = [
        f" -  **Version {latest}** ({latest.date}{', current release' if is_current else ''}):",
        f"    [GitHub release page]({_GITHUB_URL}{latest})",
    ]
    if versions := [v for v in documented if v[:2] == latest.version[:2]]:
        version = ".".join(map(str, max(versions)))
        note = "" if version == str(latest) else f" (built for {version})"
        lines.append(f"    and [generated documentation](/{version}/index.html){note}")
    if earlier:
        links = ", ".join(release.link for release in reversed(earlier))
        lines.append(f"    <br>Earlier releases in this series: {links}")
    return "\n".join(lines)


def render_release_history(cfg: Config) -> str:
    """Render a Markdown list of all X.Y series, newest first."""
    series: dict[tuple[int, ...], list[Release]] = {}
    for release in list_releases(cfg):
        series.setdefault(release.version[:2], []).append(release)
    if not series:
        return _PLACEHOLDER
    directories = cfg.path("documentation", "output_dir").glob("*/")
    documented = [version for path in directories if (version := _parse_version(path.name))]
    return "\n\n".join(
        _render_series(series[key], documented, is_current=key == max(series)) for key in sorted(series, reverse=True)
    )
