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

"""List of publications that use deal.II, generated from BibTeX files."""

from __future__ import annotations

import html
import re
import unicodedata
from collections import Counter
from typing import NamedTuple

from .config import Config
from .utils import render_template

_PLACEHOLDER = """\
!!! info "Publication list not available"
    This list is generated from
    [dealii/publication-list](https://github.com/dealii/publication-list). Run
    `make setup` and enable the publication list to clone it.
"""

_MONTHS = {
    "jan": "January", "feb": "February", "mar": "March", "apr": "April",
    "may": "May", "jun": "June", "jul": "July", "aug": "August",
    "sep": "September", "oct": "October", "nov": "November", "dec": "December",
}  # fmt: skip

_ENTRY = re.compile(r"@(\w+)\s*\{")
_KEY = re.compile(r"\s*([^\s,}]*)")
_FIELD = re.compile(r"(?:[\s,]|%[^\n]*\n)*([\w-]+)\s*=\s*")
_MACRO = re.compile(r"[^\s,{}\"#]*")
_CONCATENATION = re.compile(r"\s*#\s*")
_DELIMITER = re.compile(r"\\.|[{}\"]", re.DOTALL)


class Entry(NamedTuple):
    type: str
    key: str
    fields: dict[str, str]

    @property
    def year(self) -> int:
        """Publication year, or 0 if there is none."""
        match = re.search(r"\b(19|20)\d\d\b", self.fields.get("year", ""))
        return int(match[0]) if match else 0


def _read_group(text: str, start: int) -> tuple[str, int]:
    """Read the {...} or "..." group at start; return its content and end."""
    closing = "}" if text[start] == "{" else '"'
    depth = 0
    for match in _DELIMITER.finditer(text, start + 1):
        if depth == 0 and match[0] == closing:
            return text[start + 1 : match.start()], match.end()
        depth += {"{": 1, "}": -1}.get(match[0], 0)
    raise ValueError(f"unbalanced BibTeX group: {text[start : start + 80]!r}")


def _read_value(text: str, pos: int, macros: dict[str, str]) -> tuple[str, int]:
    """Read a field value, which may be several parts joined by #."""
    value = ""
    while True:
        if text.startswith(("{", '"'), pos):
            part, pos = _read_group(text, pos)
        else:
            macro = _MACRO.match(text, pos)
            part, pos = macros.get(macro[0].lower(), macro[0]), macro.end()
        value += part
        if not (match := _CONCATENATION.match(text, pos)):
            return value, pos
        pos = match.end()


def parse_bibtex(text: str) -> list[Entry]:
    entries = []
    macros = dict(_MONTHS)
    pos = 0
    while match := _ENTRY.search(text, pos):
        entry_type, pos = match[1].lower(), match.end()
        if entry_type in ("comment", "preamble"):
            _, pos = _read_group(text, pos - 1)
            continue
        key = ""
        if entry_type != "string":
            match = _KEY.match(text, pos)
            key, pos = match[1], match.end()
        fields = {}
        while match := _FIELD.match(text, pos):
            fields[match[1].lower()], pos = _read_value(text, match.end(), macros)
        if entry_type == "string":
            macros |= fields
        else:
            entries.append(Entry(entry_type, key, fields))
    return entries


_ACCENTS = {
    '"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303",
    "=": "\u0304", ".": "\u0307", "c": "\u0327", "v": "\u030c", "u": "\u0306",
    "H": "\u030b", "r": "\u030a", "k": "\u0328", "d": "\u0323",
}  # fmt: skip

_COMMANDS = {
    "aa": "å", "AA": "Å", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "o": "ø", "O": "Ø",
    "l": "ł", "L": "Ł", "ss": "ß", "i": "ı", "j": "ȷ", "dots": "…", "ldots": "…",
    "textmu": "µ", "textdegree": "°", "textregistered": "®", "texttrademark": "™",
    "copyright": "©", "textquoteleft": "‘", "textquoteright": "’", "textendash": "–",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν",
    "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "ϕ", "varphi": "φ",
    "chi": "χ", "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ",
    "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "infty": "∞", "leftrightarrow": "↔", "rightarrow": "→", "to": "→", "times": "×",
    "cdot": "·", "circ": "∘", "pm": "±", "leq": "≤", "geq": "≥", "approx": "≈", "ell": "ℓ",
    "nabla": "∇", "partial": "∂",
}  # fmt: skip

_PUNCTUATION = {
    r"\&amp;": "&amp;", r"\%": "%", r"\_": "_", r"\$": "$", r"\#": "#",
    "---": "\u2014", "--": "\u2013", "``": "“", "''": "”", "~": " ",
}  # fmt: skip

# Letter accents such as \c must not match the start of a command such as \chi.
_ACCENT = re.compile(r"""\\(?:(["'`^~=.])|([cvuHrkd])(?![A-Za-z]))\s*\{?\\?([A-Za-z])\}?""")
_COMMAND = re.compile(r"\\([A-Za-z]+)(?:\{\}|\s+)?")
_MATH = re.compile(r"(?<!\\)\$([^$]*)\$")
_MATH_SCRIPT = re.compile(r"([\^_])\s*(\{(?:[^{}]|\{[^{}]*\})*\}|\\[A-Za-z]+|[^\s{}])")
_TEXT_SCRIPT = re.compile(r"\\text(sup|sub)(?:er)?script(\{[^{}]*\})")


def _convert_commands(text: str) -> str:
    return _COMMAND.sub(lambda m: _COMMANDS.get(m[1], m[0]), text)


def _convert_math(match: re.Match[str]) -> str:
    """Convert a formula to HTML and drop the $ signs."""
    formula = re.sub(r"\^(\\circ|\{\\circ\})", "°", match[1])
    tags = {"^": "sup", "_": "sub"}
    formula = _MATH_SCRIPT.sub(lambda m: f"<{tags[m[1]]}>{m[2]}</{tags[m[1]]}>", formula)
    return _convert_commands(formula)


def latex_to_html(text: str) -> str:
    """Convert the LaTeX markup found in BibTeX fields to HTML."""
    text = html.escape(text, quote=False)
    text = _MATH.sub(_convert_math, text)
    text = _TEXT_SCRIPT.sub(r"<\1>\2</\1>", text)
    # Accents go before punctuation, which would turn the ~ of \~n into a space.
    text = _ACCENT.sub(lambda m: unicodedata.normalize("NFC", m[3] + _ACCENTS[m[1] or m[2]]), text)
    text = _convert_commands(text)
    for latex, replacement in _PUNCTUATION.items():
        text = text.replace(latex, replacement)
    # What remains are formatting commands such as \emph{...}: keep the argument.
    text = re.sub(r"\\[A-Za-z]+\s*(?=\{)|[{}]", "", text)
    return " ".join(text.split())


_THESES = {"phdthesis": "PhD thesis", "mastersthesis": "Master's thesis"}
_VENUE_FORMATS = {
    "journal": "<em>{}</em>",
    "booktitle": "In: <em>{}</em>",
    "howpublished": "{}",
    "school": "{}",
    "institution": "{}",
    "publisher": "{}",
    "address": "{}",
    "volume": "vol. {}",
    "number": "no. {}",
    "pages": "pp. {}",
    "year": "{}",
}
_BIBTEX_FIELDS = (
    "author", "editor", "title", "booktitle", "journal", "publisher",
    "school", "institution", "year", "month", "volume", "number",
    "pages", "edition", "note", "url", "doi",
)  # fmt: skip


def _format_author(author: str) -> str:
    """Abbreviate the first names of an author: `Last, First Middle` to `F. M. Last`."""
    name = latex_to_html(author)
    if name == "others":
        return "et al."
    if author.startswith("{") and _read_group(author, 0)[1] == len(author):
        return name  # a fully braced name is literal
    if "," in name:
        last, first, *suffix = (part.strip() for part in name.split(","))
    else:
        *first, last = name.split()
        first, suffix = " ".join(first), []
    initials = ["-".join(f"{part[0]}." for part in word.split("-") if part) for word in first.split()]
    return ", ".join([" ".join([*initials, last]), *suffix])


def format_authors(field: str) -> str:
    """Format a BibTeX author field; `and` inside braces does not separate authors."""
    authors: list[list[str]] = [[]]
    depth = 0
    for word in field.split():
        if word == "and" and depth == 0:
            authors.append([])
        else:
            authors[-1].append(word)
            depth += word.count("{") - word.count("}")
    return ", ".join(_format_author(" ".join(words)) for words in authors if words)


def _format_venue(entry: Entry) -> str:
    fields = {name: latex_to_html(value) for name, value in entry.fields.items() if value}
    if "school" in fields:
        fields["school"] = f"{_THESES.get(entry.type, 'Thesis')}, {fields['school']}"
    if "volume" in fields and "number" in fields:
        fields["volume"] += f"({fields.pop('number')})"
    venue = ", ".join(template.format(fields[name]) for name, template in _VENUE_FORMATS.items() if name in fields)
    if "note" in fields:
        venue += f" ({fields['note']})"
    return venue + "." if venue else ""


def _describe(entry: Entry) -> dict[str, object]:
    """Collect what the template shows of an entry."""
    fields = {name: value.strip() for name, value in entry.fields.items() if value.strip()}
    if "doi" in fields:
        fields["doi"] = re.sub(r"^https?://(dx\.)?doi\.org/", "", fields["doi"], flags=re.IGNORECASE)

    links = {"DOI": f"https://doi.org/{fields['doi']}"} if "doi" in fields else {}
    links |= {label: fields[name] for name, label in (("url", "URL"), ("preprint", "Preprint")) if name in fields}

    body = ",\n".join(f"  {name:<10} = {{{fields[name]}}}" for name in _BIBTEX_FIELDS if name in fields)
    bibtex = html.escape(f"@{entry.type}{{{entry.key},\n{body}\n}}")
    details = {name.title(): latex_to_html(fields[name]) for name in ("abstract", "review") if name in fields}
    details["BibTeX"] = f"<pre>{bibtex}</pre>"

    return {
        "key": entry.key,
        "year": entry.year,
        "authors": format_authors(fields.get("author") or fields.get("editor", "")),
        "title": latex_to_html(fields.get("title", "")),
        "venue": _format_venue(entry),
        "links": links,
        "details": details,
    }


def render_publications(cfg: Config) -> str:
    """Render the bar chart, search box, and list of all publications."""
    entries = []
    if cfg["publications"]["enabled"]:
        for file in cfg.path("publications", "path").glob("publications-[0-9]*.bib"):
            entries += parse_bibtex(file.read_text(encoding="utf-8", errors="replace"))
    if not entries:
        return _PLACEHOLDER
    entries.sort(key=lambda e: (-e.year, e.fields.get("author", "").lower(), e.key.lower()))
    counts = Counter(entry.year for entry in entries if entry.year)
    return render_template(
        "publications.html",
        counts=[(year, counts[year]) for year in range(min(counts), max(counts) + 1)],
        incomplete_years=cfg["publications"]["incomplete_years"],
        entries=[_describe(entry) for entry in entries],
    )
