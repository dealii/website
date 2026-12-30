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

"""Static recursive directory index generator for /downloads/."""

from __future__ import annotations

import datetime
import hashlib
import html
import os
import re
from pathlib import Path


def _human_size(num_bytes: int) -> str:
    """Format a byte count using base-1024 units (B through TB)."""
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024.0 or unit == "TB":
            return f"{int(size)} B" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{num_bytes} B"


def _natural_key(name: str) -> list[int | str]:
    """
    Split a filename into alternating case-folded strings and integers so
    version numbers such as 9.10.0 sort after 9.8.0.
    """
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


def _fmt_mtime(mtime: float) -> str:
    """Format a POSIX timestamp as a UTC date and time string."""
    return datetime.datetime.fromtimestamp(mtime, tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _render_index_html(rel_dir: Path, dirs: list[tuple[str, float]], files: list[tuple[str, int, float]]) -> str:
    """
    Render a standalone HTML directory listing page for rel_dir under
    /downloads/, including breadcrumb navigation, subdirectories, and files.
    """
    rel_str = "/" if rel_dir == Path(".") else f"/{rel_dir.as_posix()}/"
    title = f"Index of /downloads{rel_str}"

    crumbs = ['<a href="/">deal.II</a>', '<a href="/downloads/">downloads</a>']
    if rel_dir != Path("."):
        acc = Path("/downloads")
        for part in rel_dir.parts:
            acc = acc / part
            crumbs.append(f'<a href="{html.escape(acc.as_posix(), quote=True)}/">{html.escape(part)}</a>')

    parent_href = "/" if rel_dir == Path(".") else "../"
    rows = [f'<tr class="dir"><td><a href="{parent_href}">../</a></td><td class="m">—</td><td class="s">—</td></tr>']
    for name, mtime in dirs:
        rows.append(
            f'<tr class="dir"><td><a href="{html.escape(name, quote=True)}/">{html.escape(name)}/</a></td>'
            f'<td class="m">{_fmt_mtime(mtime)}</td><td class="s">—</td></tr>'
        )
    for name, size, mtime in files:
        rows.append(
            f'<tr><td><a href="{html.escape(name, quote=True)}">{html.escape(name)}</a></td>'
            f'<td class="m">{_fmt_mtime(mtime)}</td><td class="s">{_human_size(size)}</td></tr>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{html.escape(title)} — The deal.II Finite Element Library</title>
  <style>
    *{{box-sizing:border-box}}body{{margin:0;font-family:system-ui,-apple-system,Roboto,sans-serif;color:#1f2933;line-height:1.5}}
    header{{background:#546e7a;color:#fff;padding:.9rem 1.5rem;font-size:.95rem}}header a{{color:#fff;text-decoration:none}}header a:hover{{text-decoration:underline}}
    main{{max-width:68rem;margin:1.5rem auto;padding:0 1.5rem 2.5rem}}h1{{font-size:1.4rem;margin:0 0 1rem;font-weight:600}}
    table{{width:100%;border-collapse:collapse;font-size:.92rem}}th,td{{padding:.45rem .6rem;border-bottom:1px solid #e4e7eb;text-align:left}}
    th{{font-weight:600;color:#616e7c;border-bottom-width:2px}}tr:hover td{{background:#f5f7fa}}
    td:first-child{{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;word-break:break-all}}
    .m,.s{{white-space:nowrap;color:#616e7c}}.s{{text-align:right}}tr.dir td:first-child a{{font-weight:600}}
    a{{color:#1f5c8b;text-decoration:none}}a:hover{{text-decoration:underline}}
  </style>
</head>
<body>
  <header>{" / ".join(crumbs)}</header>
  <main>
    <h1>{html.escape(title)}</h1>
    <table>
      <thead><tr><th>Name</th><th>Last Modified</th><th class="s">Size</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
  </main>
</body>
</html>
"""


def generate_downloads_tree(tarballs_dir: Path, dst_dir: Path) -> int:
    """
    Walk tarballs_dir recursively, write a static index.html in each
    corresponding subdirectory of dst_dir, and symlink every regular file into
    dst_dir. Hidden entries and any existing index.html files are skipped.
    Returns the number of files linked.
    """
    if not tarballs_dir.is_dir():
        return 0

    linked = 0
    for root, dirnames, filenames in os.walk(tarballs_dir, followlinks=True):
        dirnames[:] = sorted((d for d in dirnames if not d.startswith(".")), key=_natural_key)
        src_root = Path(root)
        rel_dir = src_root.relative_to(tarballs_dir)
        out_dir = dst_dir / rel_dir
        out_dir.mkdir(parents=True, exist_ok=True)

        dirs_meta = [(d, (src_root / d).stat().st_mtime) for d in dirnames]
        files_meta: list[tuple[str, int, float]] = []
        for fname in sorted((f for f in filenames if not f.startswith(".") and f != "index.html"), key=_natural_key, reverse=True):
            src_file = src_root / fname
            if not src_file.is_file():
                continue
            st = src_file.stat()
            files_meta.append((fname, st.st_size, st.st_mtime))
            os.symlink(src_file.resolve(), out_dir / fname)
            linked += 1

        (out_dir / "index.html").write_text(_render_index_html(rel_dir, dirs_meta, files_meta), encoding="utf-8")

    return linked


def fingerprint_tarballs(tarballs_dir: Path | None) -> str:
    """
    Compute a SHA-256 digest over the relative paths, file sizes, and
    modification times under tarballs_dir so update_all can detect added,
    removed, or replaced archives without reading their contents.
    """
    if tarballs_dir is None or not tarballs_dir.is_dir():
        return "none"
    h = hashlib.sha256()
    for root, dirnames, filenames in os.walk(tarballs_dir, followlinks=True):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        rel = Path(root).relative_to(tarballs_dir).as_posix()
        h.update(f"D:{rel}\n".encode())
        for fname in sorted(f for f in filenames if not f.startswith(".")):
            try:
                st = (Path(root) / fname).stat()
                h.update(f"F:{rel}/{fname}:{st.st_size}:{st.st_mtime_ns}\n".encode())
            except OSError:
                continue
    return h.hexdigest()
