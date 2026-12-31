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

"""Doxygen documentation builds of deal.II releases and the development version."""

from __future__ import annotations

import datetime
import hashlib
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from .config import ROOT, Config
from .releases import list_releases
from .utils import atomic_symlink, git, git_head, update_repo


def install_pinned(cfg: Config, tool: str) -> Path | None:
    """
    Install the archive pinned by the documentation.<tool>_* settings and
    return its directory, or None if <tool>_download is false. The pin is
    stored in the directory, so changing it replaces the installation.
    """
    doc = cfg["documentation"]
    if not doc[f"{tool}_download"]:
        return None
    url, sha256, target = doc[f"{tool}_url"], doc[f"{tool}_sha256"], cfg.path("documentation", f"{tool}_dir")
    pin, pin_file = f"{url}\n{sha256}\n", target / ".pinned"
    if pin_file.is_file() and pin_file.read_text(encoding="utf-8") == pin:
        return target

    print(f"-- downloading {url}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        archive, unpacked = Path(tmp, "archive"), Path(tmp, "unpacked")
        urllib.request.urlretrieve(url, archive)
        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if digest != sha256:
            raise RuntimeError(f"SHA-256 mismatch for {url}: expected {sha256}, got {digest}")
        with tarfile.open(archive) as tar:
            tar.extractall(unpacked, filter="data")
        (top_level,) = unpacked.iterdir()
        (top_level / ".pinned").write_text(pin, encoding="utf-8")
        shutil.rmtree(target, ignore_errors=True)
        top_level.rename(target)
    print(f"-- installed {target}")
    return target


def _cmake_args(cfg: Config) -> list[str]:
    """Install the pinned tools and return the CMake arguments that select them."""
    args = ["-DDEAL_II_DOXYGEN_USE_MATHJAX=ON"]
    if install_pinned(cfg, "mathjax"):
        args += ["-DDEAL_II_DOXYGEN_USE_ONLINE_MATHJAX=OFF", "-DMATHJAX_PATH=/mathjax"]
    else:
        args += ["-DDEAL_II_DOXYGEN_USE_ONLINE_MATHJAX=ON"]
    if doxygen := install_pinned(cfg, "doxygen"):
        args += [f"-DDOXYGEN_EXECUTABLE={doxygen}/bin/doxygen"]
    return args + cfg["documentation"]["cmake_extra_args"]


def _build(cfg: Config, source: Path, version: str, cmake_args: list[str], destination: Path) -> None:
    """Build the documentation of the deal.II tree source and move it to destination."""
    print(f"-- building documentation ({version})")
    jobs = cfg["documentation"]["jobs"]
    with tempfile.TemporaryDirectory(prefix="doc-build-", dir=_staging_dir(cfg)) as tmp:
        build, install = Path(tmp, "build"), Path(tmp, "install")
        build.mkdir()
        cmake = [
            "cmake",
            "-GNinja",
            "-DCMAKE_BUILD_TYPE=Debug",
            "-DDOCUMENTATION=ON",
            f"-DDEAL_II_CODE_GALLERY_DIRECTORY={cfg.path('documentation', 'code_gallery_path')}",
            f"-DCMAKE_INSTALL_PREFIX={install}",
            f"-DDEAL_II_PACKAGE_VERSION={version}",
            *cmake_args,
            source,
        ]
        subprocess.run(cmake, cwd=build, check=True)
        subprocess.run(["ninja", "documentation", *([f"-j{jobs}"] if jobs else [])], cwd=build, check=True)
        for log in ("doxygen.log", "doxygen.err"):
            if (build / log).is_file():
                shutil.copy2(build / log, install / "doc")
        (install / "doc").rename(destination)


def _staging_dir(cfg: Config) -> Path:
    path = cfg.path("documentation", "output_dir") / ".staging"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _update_release(cfg: Config, cmake_args: list[str]) -> None:
    """Build the latest release if it is missing and point `current` at it."""
    releases = list_releases(cfg)
    if not releases:
        print("-- no release tags found; skipping release documentation")
        return
    version = str(releases[-1])
    output_dir = cfg.path("documentation", "output_dir")
    if not (output_dir / version).exists():
        dealii = cfg.path("documentation", "dealii_path")
        with tempfile.TemporaryDirectory(prefix="worktree-", dir=_staging_dir(cfg)) as worktree:
            git(dealii, "worktree", "add", "--detach", worktree, f"v{version}")
            try:
                _build(cfg, Path(worktree), version, cmake_args, output_dir / version)
            finally:
                git(dealii, "worktree", "remove", "--force", worktree)
    atomic_symlink(version, output_dir / "current")


def _update_developer(cfg: Config, cmake_args: list[str], force: bool) -> None:
    """
    Rebuild the development version if the checkouts or the toolchain changed
    since the last successful build.
    """
    doc = cfg["documentation"]
    dealii = cfg.path("documentation", "dealii_path")
    link = cfg.path("documentation", "output_dir") / "developer"
    revision_file = ROOT / "cache" / "developer-docs.revision"
    revision = (
        f"dealii={git_head(dealii)}\n"
        f"code-gallery={git_head(cfg.path('documentation', 'code_gallery_path'))}\n"
        f"doxygen={doc['doxygen_url'] if doc['doxygen_download'] else 'system'}\n"
        f"cmake={' '.join(cmake_args)}\n"
    )
    if not force and link.exists() and revision_file.is_file() and revision_file.read_text("utf-8") == revision:
        print("-- developer documentation is up to date")
        return

    now = datetime.datetime.now(datetime.UTC)
    version = f"GIT {git(dealii, 'describe', '--always')} {now:%Y-%m-%d %H:%M:%S+00:00}"
    staging = _staging_dir(cfg)
    build = staging / f"developer-{now:%Y%m%dT%H%M%SZ}"
    _build(cfg, dealii, version, cmake_args, build)
    atomic_symlink(Path(".staging", build.name), link)
    revision_file.parent.mkdir(exist_ok=True)
    revision_file.write_text(revision, encoding="utf-8")
    for old in staging.glob("developer-*"):
        if old != build:
            shutil.rmtree(old, ignore_errors=True)


def update_documentation(cfg: Config, force: bool) -> None:
    """Update the deal.II checkouts and build whatever documentation is out of date."""
    cmake_args = _cmake_args(cfg)
    update_repo(*cfg.repo("documentation", "code_gallery_"))
    update_repo(*cfg.repo("documentation", "dealii_"))
    _update_release(cfg, cmake_args)
    _update_developer(cfg, cmake_args, force)
