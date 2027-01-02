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

"""Show the header of the website above the pages of the doxygen manuals."""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

import material
from markupsafe import Markup

from .utils import render_template

_ICONS = Path(material.__file__).parent / "templates" / ".icons"

_TITLE_AREA = re.compile(
    r'(?P<top><div id="top">[^\n]*\n)<div id="titlearea">.*?version (?P<version>[^<]+)<.*?</table>\s*</div>',
    flags=re.DOTALL,
)

_HEAD = """\
<link rel="preload" href="/assets/fonts/SpaceGrotesk-Bold.woff2" as="font" type="font/woff2" crossorigin/>
<link href="/stylesheets/manual.css?v=5" rel="stylesheet"/>
"""

# Below this width in pixels, the website shows its menu behind a button; see extra.css.
_BUTTON_WIDTH = 1220
_MEDIA_BLOCK = re.compile(r"^@media[^{]*76[78]px.*?^\}", flags=re.DOTALL | re.MULTILINE)
_MENU_RULE = re.compile(r"\.sm-dox|#main-menu|\.main-menu-btn|#MSearch|#titlearea|#top\b")


def menu_entries(nav) -> list[tuple[str, str]]:
    """Return the titles and root-relative addresses of the main menu."""
    return [(item.title, _address(item)) for item in nav.items]


def _address(item) -> str:
    while item.is_section:
        item = item.children[0]
    return item.url if item.is_link else "/" + item.url.removeprefix("./")


def add_header(
    manual: Path, destination: Path, name: str, menu: list[tuple[str, str]], repo_url: str, extra: dict
) -> None:
    """Copy a manual to destination with our header. Files that do not change are hard links."""
    header = render_template(
        "manual_header.html.j2",
        menu=menu,
        current=f"/{name}/",
        repo_url=repo_url,
        stars=extra["stars"],
        release=extra["release"],
        burger_icon=_icon("material/menu"),
        repo_icon=_icon("fontawesome/brands/github"),
    )
    shutil.copytree(manual, destination, copy_function=_link_or_copy)
    directory = destination / "doxygen" / "deal.II"
    _move_menu_breakpoint(directory)
    pages = list(directory.glob("*.html"))
    unchanged = [page.name for page in pages if not _change_page(page, header)]
    print(f"-- /{name}/: {len(pages) - len(unchanged)} pages have the header of the website, {len(unchanged)} do not")
    # Graphs and the like have no title. Many such pages mean that doxygen changed.
    if len(unchanged) > 0.05 * len(pages):
        raise RuntimeError(f"/{name}/: cannot find the title in {len(unchanged)} pages, such as {unchanged[0]}")


def _icon(name: str) -> Markup:
    return Markup((_ICONS / f"{name}.svg").read_text(encoding="utf-8"))


def _link_or_copy(source: str, target: str) -> None:
    try:
        os.link(source, target)
    except OSError:  # different file systems
        shutil.copy2(source, target)


def _move_menu_breakpoint(directory: Path) -> None:
    """Switch the menu of doxygen to its version for small screens at the same width as ours."""

    def move(match: re.Match[str]) -> str:
        if not _MENU_RULE.search(match[0]):
            return match[0]
        return match[0].replace("768px", f"{_BUTTON_WIDTH}px", 1).replace("767px", f"{_BUTTON_WIDTH - 1}px", 1)

    for name in ("tabs.css", "doxygen-awesome.css", "custom.css"):
        css = (directory / name).read_text(encoding="utf-8")
        _replace_file(directory / name, _MEDIA_BLOCK.sub(move, css))
    script = (directory / "menu.js").read_text(encoding="utf-8")
    _replace_file(directory / "menu.js", script.replace("MOBILE_WIDTH = 768", f"MOBILE_WIDTH = {_BUTTON_WIDTH}"))


def _change_page(page: Path, header: str) -> bool:
    html = page.read_text(encoding="utf-8")
    title = _TITLE_AREA.search(html)
    if not title:
        return False
    title_area = f'{header}{title["top"]}<div id="titlearea">{_version_label(title["version"])}</div>'
    html = html.replace(title[0], title_area, 1)
    html = html.replace('placeholder="Search"', 'placeholder="Search the manual"', 1)
    html = html.replace("</head>", _HEAD + "</head>", 1)
    _replace_file(page, html)
    return True


def _version_label(version: str) -> str:
    """Shorten versions such as "GIT 2a16d3b5cc 2027-01-01 19:25:08+00:00"."""
    development = re.match(r"GIT .*?(\d{4}-\d{2}-\d{2})", version)
    label = f"Development, {development[1]}" if development else f"Version {version}"
    return f'<span id="projectnumber" title="Version {version}">{label}</span>'


def _replace_file(path: Path, text: str) -> None:
    # Writing to the file would change the original, too, since it is a hard link.
    path.unlink()
    path.write_text(text, encoding="utf-8")
