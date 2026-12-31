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

"""Static index pages for the /downloads/ mirror of release tarballs."""

from __future__ import annotations

import datetime
import os
import re
from pathlib import Path
from typing import NamedTuple

from .utils import render_template


class Item(NamedTuple):
    name: str
    mtime: float
    bytes: int

    @property
    def date(self) -> str:
        return f"{datetime.datetime.fromtimestamp(self.mtime, datetime.UTC):%Y-%m-%d %H:%M UTC}"

    @property
    def size(self) -> str:
        if self.bytes < 1024:
            return f"{self.bytes} B"
        size = self.bytes / 1024
        for unit in ("KB", "MB", "GB"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


def _natural_key(item: Item) -> list[int | str]:
    """Sort key that puts 9.10.0 after 9.8.0."""
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", item.name)]


def list_tarballs(tarballs_dir: Path) -> list[tuple[Path, list[Item], list[Item]]]:
    """
    List the relative path, subdirectories, and files (newest version first)
    of every directory below tarballs_dir. Hidden entries, index.html files,
    and dangling symlinks are skipped.
    """

    def items(root: str, names: list[str]) -> list[Item]:
        stats = [(name, Path(root, name).stat()) for name in names]
        return sorted((Item(name, stat.st_mtime, stat.st_size) for name, stat in stats), key=_natural_key)

    listing = []
    for root, dirs, files in os.walk(tarballs_dir, followlinks=True):
        dirs[:] = sorted(name for name in dirs if not name.startswith("."))
        files = [f for f in files if not f.startswith(".") and f != "index.html" and Path(root, f).is_file()]
        listing.append((Path(root).relative_to(tarballs_dir), items(root, dirs), items(root, files)[::-1]))
    return listing


def generate_downloads(tarballs_dir: Path, output_dir: Path) -> None:
    """Write an index.html for every directory and symlink all files next to it."""
    for path, dirs, files in list_tarballs(tarballs_dir):
        (output_dir / path).mkdir(parents=True)
        for file in files:
            (output_dir / path / file.name).symlink_to((tarballs_dir / path / file.name).resolve())
        index = render_template("downloads.html", path=path, dirs=dirs, files=files)
        (output_dir / path / "index.html").write_text(index, encoding="utf-8")
