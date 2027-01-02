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

"""Redirects from redirects.toml, for Apache and for the local server."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import NamedTuple

_VERSION = r"(current|developer|\d+\.\d+\.\d+)"


class Redirect(NamedTuple):
    pattern: str  # regular expression for the whole path
    target: str  # may refer to the first group of pattern as $1
    status: int
    unless: str | None = None  # file relative to the website; no redirect if it exists


def load_redirects() -> list[Redirect]:
    """Return all redirects in the order in which they have to be tried."""
    data = tomllib.loads(Path(__file__).with_name("redirects.toml").read_text(encoding="utf-8"))
    redirects = [Redirect(_pattern(source), target, 301) for source, target in data["permanent"].items()]
    redirects += [Redirect(_pattern(source), target, 302) for source, target in data["temporary"].items()]
    for page, target in data["documentation"].items():
        path = re.escape(page).replace(r"\*", "([^/]+)")
        if page == "index.html":
            path = f"(?:{path})?"
        redirects.append(
            Redirect(
                pattern=f"^/{_VERSION}/{path}$",
                target=target if target.startswith("/") else f"/$1/{target}",
                status=301,
                unless=f"/$1/{page.replace('*', '$2')}",
            )
        )
    return redirects


def _pattern(source: str) -> str:
    """Return the pattern for source; the slash at the end of a directory is optional."""
    pattern = re.escape(source.removesuffix("/"))
    return f"^{pattern}/?$" if source.endswith("/") else f"^{pattern}$"


def find_redirect(path: str, site: Path) -> tuple[str, int] | None:
    """Return the target and the status if path is redirected on the website in site."""
    for redirect in load_redirects():
        if match := re.match(redirect.pattern, path):

            def expand(template: str, match: re.Match[str] = match) -> str:
                return re.sub(r"\$(\d)", lambda group: match[int(group[1])], template)

            if redirect.unless and (site / expand(redirect.unless).lstrip("/")).is_file():
                continue
            return expand(redirect.target), redirect.status
    return None


def render_apache() -> str:
    """Return the mod_rewrite rules for all redirects."""
    lines = []
    for redirect in load_redirects():
        if redirect.unless:
            lines.append(f'  RewriteCond "%{{DOCUMENT_ROOT}}{redirect.unless}" !-f')
        lines.append(f'  RewriteRule "{redirect.pattern}" "{redirect.target}" [R={redirect.status},L]')
    return "\n".join(lines)


if __name__ == "__main__":
    print(render_apache())
