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

"""Helpers for git checkouts, atomic symlinks, and HTML templates."""

from __future__ import annotations

import subprocess
from pathlib import Path

import jinja2

_templates = jinja2.Environment(
    loader=jinja2.FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


def render_template(name: str, **context: object) -> str:
    return _templates.get_template(name).render(context)


def atomic_symlink(target: str | Path, link: Path) -> None:
    """Create or replace link such that readers never find it missing."""
    tmp = link.with_name(f".{link.name}.tmp")
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(target)
    tmp.replace(link)


def git(repo: Path, *args: str) -> str:
    """Run a git command in repo and return its stripped standard output."""
    return subprocess.run(["git", *args], cwd=repo, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()


def git_head(repo: Path) -> str:
    return git(repo, "rev-parse", "HEAD")


def clone_repo(url: str, branch: str, path: Path) -> bool:
    """Clone a repository unless path already is a checkout; return whether it did."""
    if (path / ".git").exists():
        return False
    print(f"-- cloning {url} (branch {branch}) into {path}")
    subprocess.run(["git", "clone", "--branch", branch, url, path], check=True)
    return True


def update_repo(url: str, branch: str, path: Path) -> None:
    """
    Clone the repository if needed, otherwise fetch it including tags. If
    upstream moved, hard-reset the checkout to it, discarding local changes.
    """
    if clone_repo(url, branch, path):
        return
    print(f"-- updating {path} (branch {branch})")
    git(path, "fetch", "--quiet", "--tags", "origin", branch)
    if git_head(path) != git(path, "rev-parse", f"origin/{branch}"):
        git(path, "checkout", "--quiet", "--force", "-B", branch, f"origin/{branch}")
