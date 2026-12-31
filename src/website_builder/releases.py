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

"""Release history generated from the vX.Y.Z tags of the deal.II repository."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

from .config import Config
from .git_utils import run_git

_RELEASE_TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_DOC_DIR_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
_GITHUB_RELEASE_URL = "https://github.com/dealii/dealii/releases/tag/"


@dataclasses.dataclass(frozen=True, order=True)
class Release:
    """One vX.Y.Z release tag with the commit date of the tagged revision."""

    version: tuple[int, int, int]
    tag: str = dataclasses.field(compare=False)
    date: str = dataclasses.field(compare=False)

    @property
    def name(self) -> str:
        """Version string without the leading v."""
        return ".".join(str(n) for n in self.version)


def list_releases(dealii_path: Path) -> list[Release]:
    """
    Return all strict vX.Y.Z release tags in dealii_path (release candidates
    excluded), sorted by ascending version. The date is the commit date of the
    tagged revision, because some early tags were created long after the
    release they mark.
    """
    # Annotated tags fill the dereferenced field, lightweight tags the plain one.
    fmt = "%(refname:short)%09%(*committerdate:short)%(committerdate:short)"
    lines = run_git(["for-each-ref", f"--format={fmt}", "refs/tags/v*"], cwd=dealii_path).stdout.splitlines()
    releases: list[Release] = []
    for line in lines:
        tag, _, date = line.partition("\t")
        if m := _RELEASE_TAG_RE.match(tag.strip()):
            releases.append(Release(tuple(int(g) for g in m.groups()), tag.strip(), date.strip()))
    return sorted(releases)


def _documented_versions(doc_dir: Path) -> dict[tuple[int, int], tuple[int, int, int]]:
    """
    Map each X.Y release series to the highest X.Y.Z directory present in
    doc_dir.
    """
    best: dict[tuple[int, int], tuple[int, int, int]] = {}
    if doc_dir.is_dir():
        for entry in doc_dir.iterdir():
            if (m := _DOC_DIR_RE.match(entry.name)) and entry.is_dir():
                ver = tuple(int(g) for g in m.groups())
                best[ver[:2]] = max(best.get(ver[:2], ver), ver)
    return best


def render_release_history(releases: list[Release], doc_dir: Path) -> str:
    """
    Render a Markdown list with one item per X.Y release series, newest first.
    Each item names the latest patch release with its date and GitHub release
    page, links the newest generated documentation available for the series
    (which may belong to an earlier patch release), and lists the earlier
    patch releases of the series.
    """
    series: dict[tuple[int, int], list[Release]] = {}
    for rel in releases:
        series.setdefault(rel.version[:2], []).append(rel)
    documented = _documented_versions(doc_dir)
    newest = max(series, default=None)

    items: list[str] = []
    for key in sorted(series, reverse=True):
        *earlier, latest = series[key]
        current = ", current release" if key == newest else ""
        lines = [
            f" -  **Version {latest.name}** ({latest.date}{current}):",
            f"    [GitHub release page]({_GITHUB_RELEASE_URL}{latest.tag})",
        ]
        if doc := documented.get(key):
            doc_name = ".".join(str(n) for n in doc)
            note = "" if doc == latest.version else f" (built for {doc_name})"
            lines.append(f"    and [generated documentation](/{doc_name}/index.html){note}")
        if earlier:
            links = ", ".join(
                f"[{rel.name}]({_GITHUB_RELEASE_URL}{rel.tag}) ({rel.date})" for rel in reversed(earlier)
            )
            lines.append(f"    <br>Earlier releases in this series: {links}")
        items.append("\n".join(lines))
    return "\n\n".join(items)


def get_release_history_fragment(cfg: Config) -> str:
    """
    Return the release history Markdown for the MkDocs hook. The tags come
    from the deal.II checkout managed by the documentation component; an
    admonition placeholder is returned if that component is disabled or the
    checkout is missing.
    """
    if not cfg["documentation"]["enabled"]:
        return (
            '<div class="admonition info"><p class="admonition-title">Release history disabled</p>'
            "<p>This local build has <code>documentation.enabled = false</code>. "
            "Run <code>make setup</code> or enable <code>[documentation]</code> in "
            "<code>website.toml</code> to generate the release history from the tags of "
            '<a href="https://github.com/dealii/dealii">dealii/dealii</a>.</p></div>'
        )

    dealii_path = cfg.path("documentation", "dealii_path")
    if not (dealii_path / ".git").exists():
        return (
            '<div class="admonition warning"><p class="admonition-title">deal.II repository not found</p>'
            f"<p>Expected checkout at <code>{dealii_path}</code>. "
            "Run <code>make setup</code> to clone it.</p></div>"
        )

    return render_release_history(list_releases(dealii_path), cfg.path("documentation", "output_dir"))


def release_tags_fingerprint(cfg: Config) -> str:
    """
    Return the release tags as one string so update_all can detect new
    releases, or "none" when the release history is not generated.
    """
    dealii_path = cfg.path("documentation", "dealii_path")
    if not cfg["documentation"]["enabled"] or not (dealii_path / ".git").exists():
        return "none"
    return ",".join(rel.tag for rel in list_releases(dealii_path))
