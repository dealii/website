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

"""Subprocess wrappers for cloning, querying, and updating git repositories."""

from __future__ import annotations

import subprocess
from pathlib import Path


def run_git(args: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Execute a git command with captured stdout and stderr."""
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        check=check,
        capture_output=True,
        text=True,
    )


def git_head(repo_dir: Path) -> str:
    """Return the full commit hash of HEAD in repo_dir."""
    res = run_git(["rev-parse", "HEAD"], cwd=repo_dir)
    return res.stdout.strip()


def git_describe(repo_dir: Path) -> str:
    """Return a short human-readable revision string for HEAD in repo_dir."""
    res = run_git(["describe", "--always"], cwd=repo_dir)
    return res.stdout.strip()


def ensure_repo(repo_url: str, branch: str, dest: Path) -> bool:
    """
    Clone branch of repo_url into dest if no git checkout exists there yet.
    Returns True if a new clone was created, False if dest already existed.
    """
    if (dest / ".git").exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"-- cloning {repo_url} (branch {branch}) into {dest}")
    subprocess.run(
        ["git", "clone", "--branch", branch, repo_url, str(dest)],
        check=True,
    )
    return True


def update_repo(repo_url: str, branch: str, dest: Path) -> tuple[bool, str]:
    """
    Ensure dest contains a checkout of repo_url and reset it to
    origin/<branch> when upstream has advanced. Fetches tags as well so release
    tag discovery sees new tags. Returns (changed, head_sha).
    """
    if ensure_repo(repo_url, branch, dest):
        return True, git_head(dest)

    old_head = git_head(dest)
    print(f"-- updating git repository {dest} (branch {branch})")
    run_git(["fetch", "--tags", "origin", branch], cwd=dest)
    target = run_git(["rev-parse", f"origin/{branch}"], cwd=dest).stdout.strip()
    if target == old_head:
        return False, old_head

    run_git(["checkout", branch], cwd=dest)
    run_git(["reset", "--hard", f"origin/{branch}"], cwd=dest)
    return True, target
