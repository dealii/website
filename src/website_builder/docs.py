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

"""Pinned MathJax and Doxygen installation and documentation builds for deal.II."""

from __future__ import annotations

import datetime
import hashlib
import os
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request
from pathlib import Path

from .config import Config, atomic_symlink
from .git_utils import git_describe, run_git, update_repo
from .releases import list_releases


def _ensure_pinned_archive(label: str, url: str, sha256: str, target_dir: Path, marker: str) -> Path:
    """
    Download the .tar.gz archive at url, verify it against sha256, and unpack
    its single top-level directory as target_dir, unless target_dir already
    holds this exact pin. The pin is recorded in target_dir/.pinned, so a
    changed url or checksum replaces the installation. marker is a relative
    path that must exist in the unpacked tree. Returns target_dir.
    """
    expected_sha = sha256.strip().lower()
    pin = f"{url}\n{expected_sha}\n"
    stamp = target_dir / ".pinned"
    if (target_dir / marker).is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8") == pin:
        return target_dir

    print(f"-- downloading {label} from {url}")
    target_dir.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{target_dir.name}-", dir=str(target_dir.parent)) as tmp:
        tmp_path = Path(tmp)
        archive = tmp_path / "archive.tar.gz"
        urllib.request.urlretrieve(url, archive)

        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        if expected_sha and digest != expected_sha:
            raise RuntimeError(f"{label} SHA-256 mismatch: expected {expected_sha}, got {digest}")

        extracted = tmp_path / "extracted"
        extracted.mkdir()
        with tarfile.open(archive, "r:gz") as tf:
            tf.extractall(extracted, filter="data")

        children = [p for p in extracted.iterdir() if p.is_dir()]
        src_root = children[0] if len(children) == 1 else extracted
        if not (src_root / marker).is_file():
            raise RuntimeError(f"{marker} not found after unpacking {url}")
        (src_root / ".pinned").write_text(pin, encoding="utf-8")

        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.move(str(src_root), str(target_dir))

    print(f"-- installed {label} into {target_dir}")
    return target_dir


def ensure_mathjax(cfg: Config) -> Path | None:
    """
    Install the pinned MathJax archive into the configured mathjax_dir when
    documentation.mathjax_download is set and return that directory. Returns
    None otherwise; documentation then loads MathJax from the web.
    """
    doc = cfg["documentation"]
    if not doc["mathjax_download"]:
        return None
    return _ensure_pinned_archive(
        "MathJax", doc["mathjax_url"], str(doc["mathjax_sha256"]), cfg.path("documentation", "mathjax_dir"), "MathJax.js"
    )


def ensure_doxygen(cfg: Config) -> Path | None:
    """
    Install the pinned Doxygen binary release into the configured doxygen_dir
    when documentation.doxygen_download is set and return the path of the
    doxygen executable. Returns None otherwise; CMake then uses the doxygen
    it finds on the system.
    """
    doc = cfg["documentation"]
    if not doc["doxygen_download"]:
        return None
    target_dir = _ensure_pinned_archive(
        "Doxygen", doc["doxygen_url"], str(doc["doxygen_sha256"]), cfg.path("documentation", "doxygen_dir"), "bin/doxygen"
    )
    return target_dir / "bin" / "doxygen"


def _toolchain_cmake_args(cfg: Config) -> list[str]:
    """
    Install the pinned tools that are enabled and return the CMake arguments
    that select MathJax (local at /mathjax or web-based) and Doxygen (pinned
    or system), followed by documentation.cmake_extra_args.
    """
    args = ["-DDEAL_II_DOXYGEN_USE_MATHJAX=ON"]
    if ensure_mathjax(cfg) is not None:
        args += ["-DDEAL_II_DOXYGEN_USE_ONLINE_MATHJAX=OFF", "-DMATHJAX_PATH=/mathjax"]
    else:
        args += ["-DDEAL_II_DOXYGEN_USE_ONLINE_MATHJAX=ON"]
    if (doxygen := ensure_doxygen(cfg)) is not None:
        args += [f"-DDOXYGEN_EXECUTABLE={doxygen}"]
    return args + [str(x) for x in cfg["documentation"].get("cmake_extra_args", [])]


def _build_doxygen_tree(
    dealii_src: Path,
    code_gallery_src: Path,
    install_doc_dir: Path,
    package_version: str,
    cmake_extra_args: list[str],
    jobs: int,
    work_parent: Path,
) -> None:
    """
    Configure deal.II in an isolated temporary build directory with Ninja
    and Code Gallery enabled, run `ninja documentation`, copy
    doxygen.log and doxygen.err if produced, and move the installed doc tree
    to install_doc_dir.
    """
    work_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="doc-build-", dir=str(work_parent)) as tmp:
        build_dir, install_dir = Path(tmp) / "build", Path(tmp) / "install"
        build_dir.mkdir()
        install_dir.mkdir()

        cmake_cmd = [
            "cmake", "-G", "Ninja",
            "-DCMAKE_BUILD_TYPE=Debug",
            "-DDOCUMENTATION=ON",
            f"-DDEAL_II_CODE_GALLERY_DIRECTORY={code_gallery_src}",
            f"-DCMAKE_INSTALL_PREFIX={install_dir}",
            f"-DDEAL_II_PACKAGE_VERSION={package_version}",
            *cmake_extra_args,
            str(dealii_src),
        ]
        print(f"-- configuring documentation ({package_version})")
        subprocess.run(cmake_cmd, cwd=str(build_dir), check=True)

        ninja_cmd = ["ninja", "documentation", *(["-j", str(jobs)] if jobs > 0 else [])]
        print(f"-- building documentation ({package_version})")
        subprocess.run(ninja_cmd, cwd=str(build_dir), check=True)

        src_doc = install_dir / "doc"
        if not src_doc.is_dir():
            raise RuntimeError(f"Expected installed documentation at {src_doc}")
        for log_name in ("doxygen.log", "doxygen.err"):
            if (build_dir / log_name).is_file():
                shutil.copy2(build_dir / log_name, src_doc / log_name)

        if install_doc_dir.exists():
            shutil.rmtree(install_doc_dir)
        install_doc_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src_doc), str(install_doc_dir))


def _latest_release_tag(dealii_path: Path) -> tuple[str, str] | None:
    """
    Scan git tags in dealii_path for strict vX.Y.Z release tags (excluding
    release candidates) and return (tag, version) for the numerically highest
    tuple, or None if no matching tag exists.
    """
    releases = list_releases(dealii_path)
    return (releases[-1].tag, releases[-1].name) if releases else None


def _ensure_current_release_docs(cfg: Config, cmake_args: list[str]) -> bool:
    """
    Fetch tags from deal.II, determine the latest vX.Y.Z release, and build
    its documentation once via a detached git worktree if documentation/X.Y.Z
    does not exist yet, configuring with cmake_args. Keeps the documentation/current symlink pointed at the
    latest release and returns True if a build was performed.
    """
    doc = cfg["documentation"]
    dealii_path = cfg.path("documentation", "dealii_path")
    run_git(["fetch", "--tags", "origin"], cwd=dealii_path)

    latest = _latest_release_tag(dealii_path)
    if latest is None:
        print("-- no vX.Y.Z release tags found in dealii repository; skipping release docs")
        return False
    tag, release = latest

    out_dir = cfg.path("documentation", "output_dir")
    release_dir = out_dir / release
    current_link = out_dir / "current"

    if release_dir.exists():
        if not current_link.is_symlink() or os.readlink(current_link) != release:
            atomic_symlink(release, current_link)
        return False

    print(f"-- release documentation {release} missing; building from tag {tag}")

    staging = out_dir / ".staging"
    staging.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    staged_doc = staging / f"release-{release}-{ts}"

    with tempfile.TemporaryDirectory(prefix=f"worktree-{release}-", dir=str(staging)) as wt_tmp:
        wt_dir = Path(wt_tmp) / "dealii"
        run_git(["worktree", "add", "--detach", str(wt_dir), tag], cwd=dealii_path)
        try:
            _build_doxygen_tree(
                dealii_src=wt_dir,
                code_gallery_src=cfg.path("documentation", "code_gallery_path"),
                install_doc_dir=staged_doc,
                package_version=release,
                cmake_extra_args=cmake_args,
                jobs=max(0, int(doc.get("jobs", 0))),
                work_parent=staging,
            )
        finally:
            run_git(["worktree", "remove", "--force", str(wt_dir)], cwd=dealii_path, check=False)

    os.replace(staged_doc, release_dir)
    atomic_symlink(release, current_link)
    print(f"-- installed release documentation {release} and updated `current` symlink")
    return True


def update_documentation(cfg: Config, force: bool = False) -> bool:
    """
    Install the pinned MathJax and Doxygen when enabled, update deal.II and
    Code Gallery checkouts, build the latest vX.Y.Z release documentation if
    missing, and atomically rebuild developer documentation when force is set
    or the checked-out revisions or the toolchain differ from those of the
    last successful build. The built revisions are
    recorded only after publishing, so a failed build is retried on the next
    run. Returns True if any documentation tree was built.
    """
    doc = cfg["documentation"]
    if not doc["enabled"]:
        return False

    cmake_args = _toolchain_cmake_args(cfg)
    out_dir = cfg.path("documentation", "output_dir")
    out_dir.mkdir(parents=True, exist_ok=True)

    cg_path = cfg.path("documentation", "code_gallery_path")
    dealii_path = cfg.path("documentation", "dealii_path")
    _, cg_head = update_repo(doc["code_gallery_repo"], doc["code_gallery_branch"], cg_path)
    _, dealii_head = update_repo(doc["dealii_repo"], doc["dealii_branch"], dealii_path)

    built_any = _ensure_current_release_docs(cfg, cmake_args)
    dev_link = out_dir / "developer"
    revision_file = cfg.root_dir / "cache" / "developer-docs.revision"
    doxygen_pin = doc["doxygen_url"] if doc["doxygen_download"] else "system"
    revision = (
        f"dealii={dealii_head}\ncode-gallery={cg_head}\n"
        f"doxygen={doxygen_pin}\ncmake={' '.join(cmake_args)}\n"
    )
    built_revision = revision_file.read_text(encoding="utf-8") if revision_file.is_file() else ""
    if not force and dev_link.exists() and built_revision == revision:
        print("-- dealii and code-gallery did not change; developer docs up to date")
        return built_any

    staging = out_dir / ".staging"
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    staged_dev = staging / f"developer-{ts}"
    now_rfc3339 = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S+00:00")
    package_version = f"GIT {git_describe(dealii_path)} {now_rfc3339}"

    _build_doxygen_tree(
        dealii_src=dealii_path,
        code_gallery_src=cg_path,
        install_doc_dir=staged_dev,
        package_version=package_version,
        cmake_extra_args=cmake_args,
        jobs=max(0, int(doc.get("jobs", 0))),
        work_parent=staging,
    )

    atomic_symlink(Path(".staging") / staged_dev.name, dev_link)
    revision_file.parent.mkdir(parents=True, exist_ok=True)
    revision_file.write_text(revision, encoding="utf-8")
    for entry in staging.iterdir():
        if entry.name.startswith("developer-") and entry.resolve() != staged_dev.resolve():
            shutil.rmtree(entry, ignore_errors=True)
    print(f"-- updated developer documentation ({package_version})")
    return True
