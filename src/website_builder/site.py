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

"""Static site building, atomic publishing, and scheduled update orchestration."""

from __future__ import annotations

import datetime
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .config import Config, atomic_symlink, file_lock
from .docs import update_documentation
from .downloads import fingerprint_tarballs, generate_downloads_tree
from .git_utils import git_head, update_repo
from .releases import release_tags_fingerprint


def _prune_old_builds(output_dir: Path, keep_builds: int, active_dir: Path) -> None:
    """
    Remove stale build-* directories in output_dir while retaining
    active_dir and up to keep_builds newest directories.
    """
    builds = sorted(
        (p for p in output_dir.iterdir() if p.is_dir() and p.name.startswith("build-")),
        key=lambda p: p.name,
        reverse=True,
    )
    kept = 0
    for b in builds:
        if b.resolve() == active_dir.resolve() or kept < keep_builds:
            kept += 1
        else:
            shutil.rmtree(b, ignore_errors=True)


def build_site(cfg: Config, log_path: Path | None = None) -> Path:
    """
    Render the website into a fresh timestamped staging directory using
    MkDocs, populate the static /downloads/ tree when enabled, and atomically
    switch site/current to the new build. On failure, the incomplete staging
    directory is removed.
    """
    out_dir = cfg.path("site", "output_dir")
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S-%f")
    staging_dir = out_dir / f"build-{ts}"

    env = os.environ.copy()
    env.setdefault("TZ", "UTC")
    env["DEALII_WEBSITE_ROOT"] = str(cfg.root_dir)
    if cfg.config_file is not None:
        env["DEALII_WEBSITE_CONFIG"] = str(cfg.config_file)

    cmd = [
        sys.executable, "-m", "mkdocs", "build", "--clean",
        "--config-file", str(cfg.root_dir / "mkdocs.yml"),
        "--site-dir", str(staging_dir),
    ]

    try:
        proc = subprocess.run(cmd, cwd=str(cfg.root_dir), env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if proc.stdout:
            print(proc.stdout, end="")

        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                header = f"{git_head(cfg.root_dir)}\n"
            except Exception:
                header = ""
            log_path.write_text(header + (proc.stdout or ""), encoding="utf-8")

        if proc.returncode != 0:
            raise RuntimeError(f"mkdocs build failed with exit code {proc.returncode}")

        tb = cfg.optional_path("downloads", "tarballs_dir")
        if cfg["downloads"]["enabled"] and tb and tb.is_dir():
            n_files = generate_downloads_tree(tb, staging_dir / "downloads")
            print(f"-- generated static /downloads/ index ({n_files} files linked)")

        current_link = out_dir / "current"
        atomic_symlink(staging_dir.name, current_link)
        _prune_old_builds(out_dir, max(1, int(cfg["site"]["keep_builds"])), staging_dir)
        print(f"-- published site at {current_link} -> {staging_dir.name}")
        return current_link
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise


def _update_large_assets(cfg: Config) -> bool:
    """Update docs/large_assets (either as git submodule or standalone checkout)."""
    la_path = cfg.path("large_assets", "path")
    if not la_path.exists() or not any(la_path.iterdir()):
        if la_path == (cfg.root_dir / "docs" / "large_assets").resolve():
            print("-- initializing docs/large_assets submodule")
            subprocess.run(
                ["git", "submodule", "update", "--init", "--recursive", "docs/large_assets"],
                cwd=str(cfg.root_dir),
                check=True,
            )
            return True
    if (la_path / ".git").exists() or not la_path.exists():
        changed, _ = update_repo(cfg["large_assets"]["repo"], cfg["large_assets"]["branch"], la_path)
        return changed
    return False


def update_all(cfg: Config, force: bool = False) -> int:
    """
    Run a locked end-to-end update: documentation first (when enabled),
    followed by static website repositories and a conditional site rebuild.

    Documentation errors are caught and logged so that a failing Doxygen build
    does not block static website updates. Returns 0 on success or when another
    update holds the lock, and 1 if the documentation step failed.
    """
    state_file = cfg.root_dir / "cache" / "site-state.sha256"
    try:
        with file_lock(cfg.root_dir / ".locks" / "update.lock"):
            had_error = False
            changed = False

            if cfg["documentation"]["enabled"]:
                try:
                    if update_documentation(cfg, force=force):
                        print("-- rebuild triggered by documentation")
                        changed = True
                except Exception as exc:
                    print(f"ERROR: documentation update failed: {exc}", file=sys.stderr)
                    had_error = True

            if cfg["site"]["auto_pull_website"]:
                site_changed, _ = update_repo("", cfg["site"]["branch"], cfg.root_dir)
                changed = changed or site_changed

            if _update_large_assets(cfg):
                print("-- rebuild triggered by large_assets")
                changed = True

            if cfg["publications"]["enabled"]:
                pub_changed, _ = update_repo(
                    cfg["publications"]["repo"],
                    cfg["publications"]["branch"],
                    cfg.path("publications", "path"),
                )
                if pub_changed:
                    print("-- rebuild triggered by publication-list")
                    changed = True

            doc_dir = cfg.path("documentation", "output_dir")
            doc_entries = sorted(p.name for p in doc_dir.iterdir() if not p.name.startswith(".")) if doc_dir.is_dir() else []
            tb = cfg.optional_path("downloads", "tarballs_dir") if cfg["downloads"]["enabled"] else None
            state_digest = hashlib.sha256("\n".join([
                f"tarballs={fingerprint_tarballs(tb)}",
                f"docs={','.join(doc_entries)}",
                f"releases={release_tags_fingerprint(cfg)}",
                f"mathjax={(cfg.path('documentation', 'mathjax_dir') / 'MathJax.js').is_file()}",
                f"pub_enabled={cfg['publications']['enabled']}",
            ]).encode()).hexdigest()

            prev_digest = state_file.read_text(encoding="utf-8").strip() if state_file.is_file() else ""
            current_link = cfg.path("site", "output_dir") / "current"
            if changed or force or state_digest != prev_digest or not current_link.exists():
                build_site(cfg, log_path=cfg.path("site", "build_log"))
                state_file.parent.mkdir(parents=True, exist_ok=True)
                state_file.write_text(state_digest + "\n", encoding="utf-8")
            else:
                print("-- no changes detected; site is up to date")

            return 1 if had_error else 0
    except BlockingIOError:
        print("-- another update process is already running; exiting")
        return 0
