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

"""Website builds and the scheduled update."""

from __future__ import annotations

import datetime
import fcntl
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .config import ROOT, Config
from .docs import update_documentation
from .downloads import list_tarballs
from .releases import list_releases
from .utils import atomic_symlink, git_head, update_repo


def external_trees(cfg: Config) -> dict[str, Path]:
    """
    Map the top-level names under which this build links documentation, MathJax,
    and large assets to the directories and files that provide them.
    """
    trees = {}
    for path in cfg.path("documentation", "output_dir").glob("[!.]*"):
        if path.is_dir():
            trees[path.name] = path

    mathjax = cfg.path("documentation", "mathjax_dir")
    if mathjax.is_dir():
        trees["mathjax"] = mathjax

    assets = cfg.path("large_assets", "path")
    if cfg["large_assets"]["enabled"] and assets.is_dir():
        trees["large_assets"] = assets
        for pattern in ("release-papers/*.pdf", "workshops/workshop-*", "reports", "images", "logo"):
            trees |= {path.name: path for path in assets.glob(pattern)}
    return trees


def build_site(cfg: Config, log: Path | None = None) -> None:
    """
    Build the website into a new directory and switch site/current to it.
    The MkDocs output is also written to log if given.
    """
    output_dir = cfg.path("site", "output_dir")
    build = output_dir / f"build-{datetime.datetime.now(datetime.UTC):%Y%m%dT%H%M%S-%f}"
    env = {"TZ": "UTC", **os.environ}
    if cfg.file:
        env["DEALII_WEBSITE_CONFIG"] = str(cfg.file)
    mkdocs = [sys.executable, "-m", "mkdocs", "build", "--site-dir", build]
    try:
        result = subprocess.run(mkdocs, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        print(result.stdout, end="")
        if log:
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(f"{git_head(ROOT)}\n{result.stdout}", encoding="utf-8")
        result.check_returncode()
    except BaseException:
        shutil.rmtree(build, ignore_errors=True)
        raise

    atomic_symlink(build.name, output_dir / "current")
    keep = max(1, cfg["site"]["keep_builds"])
    for old in sorted(output_dir.glob("build-*"))[:-keep]:
        shutil.rmtree(old, ignore_errors=True)
    print(f"-- published {build}")


def _site_state(cfg: Config) -> str:
    """Describe everything a website build depends on."""
    tarballs_dir = cfg.tarballs_dir()
    publications = cfg.path("publications", "path")
    state = [
        cfg.data,
        git_head(ROOT),
        git_head(publications) if cfg["publications"]["enabled"] else None,
        [str(release) for release in list_releases(cfg)],
        # The target tells whether the developer manual is new.
        sorted(f"{name} {path.resolve()}" for name, path in external_trees(cfg).items()),
        list_tarballs(tarballs_dir) if tarballs_dir else None,
    ]
    return "\n".join(map(str, state)) + "\n"


def update_all(cfg: Config, force: bool) -> int:
    """
    Update documentation and repositories, then rebuild the website if anything
    it depends on changed since the last successful build. A documentation
    failure does not stop the website update but makes the return value 1.
    """
    lock_file = ROOT / ".locks" / "update.lock"
    lock_file.parent.mkdir(exist_ok=True)
    with lock_file.open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("-- another update is running; exiting")
            return 0

        status = 0
        if cfg["documentation"]["enabled"]:
            try:
                update_documentation(cfg, force)
            except Exception as error:
                print(f"ERROR: documentation update failed: {error}", file=sys.stderr)
                status = 1
        if cfg["site"]["auto_pull_website"]:
            update_repo("", cfg["site"]["branch"], ROOT)
        for section in ("large_assets", "publications"):
            if cfg[section]["enabled"]:
                update_repo(*cfg.repo(section))

        state = _site_state(cfg)
        state_file = ROOT / "cache" / "site-state"
        up_to_date = state_file.is_file() and state_file.read_text(encoding="utf-8") == state
        if up_to_date and not force and (cfg.path("site", "output_dir") / "current").exists():
            print("-- the website is up to date")
            return status
        build_site(cfg, log=cfg.path("site", "build_log"))
        state_file.parent.mkdir(exist_ok=True)
        state_file.write_text(state, encoding="utf-8")
        return status
