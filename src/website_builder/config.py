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

"""Configuration loading, validation, file locking, and atomic symlink helpers."""

from __future__ import annotations

import contextlib
import fcntl
import os
import tempfile
import tomllib
from pathlib import Path
from typing import Any, Iterator


class Config:
    """
    Merged TOML configuration backed by defaults.toml and an optional
    override file. Relative paths are resolved against root_dir.
    """

    def __init__(self, root_dir: Path, config_file: Path | None, data: dict[str, Any]) -> None:
        self.root_dir = root_dir
        self.config_file = config_file
        self.data = data

    def __getitem__(self, section: str) -> dict[str, Any]:
        """Return the configuration table for a top-level TOML section."""
        return self.data[section]

    def path(self, section: str, key: str) -> Path:
        """
        Resolve a configured filesystem path, expanding ~ and interpreting
        relative paths against root_dir.
        """
        raw = str(self.data[section][key]).strip()
        p = Path(raw).expanduser()
        return p if p.is_absolute() else (self.root_dir / p).resolve()

    def optional_path(self, section: str, key: str) -> Path | None:
        """
        Resolve an optional path setting, returning None when the configured
        value is empty or unset.
        """
        raw = str(self.data[section].get(key, "")).strip()
        return self.path(section, key) if raw else None


def find_root_dir(start: Path | None = None) -> Path:
    """
    Locate the website repository root by searching upward from start (or
    the working directory and package location) for a directory containing both
    defaults.toml and mkdocs.yml. DEALII_WEBSITE_ROOT overrides discovery.
    """
    if env_root := os.environ.get("DEALII_WEBSITE_ROOT"):
        return Path(env_root).resolve()

    for candidate in (start or Path.cwd(), Path(__file__).resolve().parents[2]):
        cur = candidate.resolve()
        for parent in (cur, *cur.parents):
            if (parent / "defaults.toml").is_file() and (parent / "mkdocs.yml").is_file():
                return parent
    return Path.cwd().resolve()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """
    Recursively merge override into a copy of base, descending into nested
    dictionaries while replacing scalar and list values.
    """
    merged = dict(base)
    for k, v in override.items():
        merged[k] = _deep_merge(merged[k], v) if isinstance(v, dict) and isinstance(merged.get(k), dict) else v
    return merged


def load_config(config_path: str | Path | None = None, root_dir: Path | None = None) -> Config:
    """
    Load defaults.toml from the repository root and merge an override file
    when present. Override precedence is: explicit config_path, the
    DEALII_WEBSITE_CONFIG environment variable, then website.toml in root_dir.
    """
    root = find_root_dir(root_dir)
    with (root / "defaults.toml").open("rb") as f:
        data: dict[str, Any] = tomllib.load(f)

    cfg_file: Path | None = None
    if config_path is not None:
        p = Path(config_path)
        cfg_file = p if p.is_absolute() else (Path.cwd() / p).resolve()
        if not cfg_file.is_file():
            raise FileNotFoundError(f"Config file not found: {cfg_file}")
    elif env_cfg := os.environ.get("DEALII_WEBSITE_CONFIG"):
        p = Path(env_cfg).resolve()
        cfg_file = p if p.is_file() else None
    elif (root / "website.toml").is_file():
        cfg_file = (root / "website.toml").resolve()

    if cfg_file is not None:
        with cfg_file.open("rb") as f:
            data = _deep_merge(data, tomllib.load(f))

    return Config(root_dir=root, config_file=cfg_file, data=data)


def format_config_summary(cfg: Config) -> str:
    """
    Format the repository root, active override file, and every effective
    TOML setting as a multi-line string for `website check`.
    """
    lines = [
        f"root_dir    = {cfg.root_dir}",
        f"config_file = {cfg.config_file or '(defaults.toml only)'}",
    ]
    for section, values in cfg.data.items():
        lines.append(f"\n[{section}]")
        for key, val in values.items():
            lines.append(f"  {key:<22} = {val}")
    return "\n".join(lines)


def validate_config(cfg: Config) -> list[str]:
    """
    Check the active configuration for missing required files or uncloned
    component directories. Returns a list of strings prefixed with ERROR: or
    WARNING:.
    """
    issues: list[str] = []
    if not (cfg.root_dir / "mkdocs.yml").is_file():
        issues.append(f"ERROR: mkdocs.yml not found in {cfg.root_dir}")
    if cfg["downloads"]["enabled"]:
        tb = cfg.optional_path("downloads", "tarballs_dir")
        if tb is None:
            issues.append("ERROR: downloads.enabled = true but downloads.tarballs_dir is empty")
        elif not tb.is_dir():
            issues.append(f"WARNING: downloads.tarballs_dir does not exist: {tb}")
    if cfg["large_assets"]["enabled"] and not cfg.path("large_assets", "path").is_dir():
        issues.append(f"WARNING: large_assets.path missing: {cfg.path('large_assets', 'path')} (run `make setup`)")
    if cfg["publications"]["enabled"] and not cfg.path("publications", "path").is_dir():
        issues.append(f"WARNING: publications.path missing: {cfg.path('publications', 'path')} (run `make setup`)")
    if cfg["documentation"]["enabled"]:
        for key in ("dealii_path", "code_gallery_path"):
            p = cfg.path("documentation", key)
            if not p.is_dir():
                issues.append(f"WARNING: documentation.{key} missing: {p}")
    return issues


@contextlib.contextmanager
def file_lock(lock_path: Path) -> Iterator[None]:
    """
    Acquire an exclusive non-blocking flock on lock_path and record the
    current PID. Raises BlockingIOError immediately if another process holds
    the lock.
    """
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("w") as f:
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            f.write(f"{os.getpid()}\n")
            f.flush()
            yield
        finally:
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def atomic_symlink(target: str | Path, link_path: Path) -> None:
    """
    Create a temporary symlink in link_path's parent directory pointing to
    target and atomically rename it over link_path so readers always observe an
    existing target.
    """
    link_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{link_path.name}.", dir=str(link_path.parent))
    os.close(fd)
    os.unlink(tmp_name)
    try:
        os.symlink(str(target), tmp_name)
        os.replace(tmp_name, link_path)
    except BaseException:
        if os.path.lexists(tmp_name):
            os.unlink(tmp_name)
        raise
