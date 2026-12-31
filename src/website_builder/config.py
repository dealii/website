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

"""Configuration: defaults.toml merged with an optional override file."""

from __future__ import annotations

import dataclasses
import os
import tomllib
from pathlib import Path
from typing import Any

# The package is installed in editable mode, so this is the website checkout.
ROOT = Path(__file__).resolve().parents[2]


@dataclasses.dataclass
class Config:
    """Effective settings. Relative paths are resolved against ROOT."""

    file: Path | None
    data: dict[str, dict[str, Any]]

    def __getitem__(self, section: str) -> dict[str, Any]:
        return self.data[section]

    def path(self, section: str, key: str) -> Path:
        return (ROOT / Path(self[section][key]).expanduser()).resolve()

    def repo(self, section: str, prefix: str = "") -> tuple[str, str, Path]:
        """Return URL, branch, and checkout path of a managed repository."""
        table = self[section]
        return table[f"{prefix}repo"], table[f"{prefix}branch"], self.path(section, f"{prefix}path")

    def tarballs_dir(self) -> Path | None:
        """Return the tarballs directory if downloads are enabled and it exists."""
        if not self["downloads"]["enabled"] or not self["downloads"]["tarballs_dir"]:
            return None
        path = self.path("downloads", "tarballs_dir")
        return path if path.is_dir() else None


def load_config(override: str | Path | None = None) -> Config:
    """
    Merge defaults.toml with the first of: the given override file, the file
    named by DEALII_WEBSITE_CONFIG, website.toml (if present).
    """
    data = tomllib.loads((ROOT / "defaults.toml").read_text(encoding="utf-8"))
    if override := override or os.environ.get("DEALII_WEBSITE_CONFIG"):
        file = Path(override).resolve()
    else:
        file = ROOT / "website.toml"
        if not file.is_file():
            return Config(None, data)
    for section, values in tomllib.loads(file.read_text(encoding="utf-8")).items():
        data.setdefault(section, {}).update(values)
    return Config(file, data)


def find_issues(cfg: Config) -> list[str]:
    """Return messages, starting with ERROR: or WARNING:, about missing directories."""
    issues = []
    if cfg["downloads"]["enabled"]:
        if not cfg["downloads"]["tarballs_dir"]:
            issues.append("ERROR: downloads.enabled = true but downloads.tarballs_dir is empty")
        elif not cfg.tarballs_dir():
            issues.append(f"WARNING: downloads.tarballs_dir does not exist: {cfg.path('downloads', 'tarballs_dir')}")
    for section, key in (
        ("large_assets", "path"),
        ("publications", "path"),
        ("documentation", "dealii_path"),
        ("documentation", "code_gallery_path"),
    ):
        if cfg[section]["enabled"] and not cfg.path(section, key).is_dir():
            issues.append(f"WARNING: {section}.{key} missing: {cfg.path(section, key)} (run `make setup`)")
    return issues
