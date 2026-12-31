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

"""Pure-Python BibTeX parser and HTML/SVG renderer for deal.II publications."""

from __future__ import annotations

import dataclasses
import html
import re
import unicodedata
from collections import Counter
from pathlib import Path

from .config import Config
from .git_utils import git_head

MONTH_MACROS = {
    "jan": "January", "feb": "February", "mar": "March", "apr": "April",
    "may": "May", "jun": "June", "jul": "July", "aug": "August",
    "sep": "September", "oct": "October", "nov": "November", "dec": "December",
}

_COMBINING_ACCENTS = {
    '"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303",
    "=": "\u0304", ".": "\u0307", "c": "\u0327", "v": "\u030c", "u": "\u0306",
    "H": "\u030b", "r": "\u030a", "k": "\u0328", "d": "\u0323",
}

# Control words that stand for a single character, in text or in math.
_NAMED_SYMBOLS = {
    "aa": "å", "AA": "Å", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ",
    "o": "ø", "O": "Ø", "l": "ł", "L": "Ł", "ss": "ß", "i": "ı", "j": "ȷ",
    "textmu": "µ", "textdegree": "°", "textregistered": "®", "texttrademark": "™",
    "textquoteleft": "‘", "textquoteright": "’", "textendash": "–", "textemdash": "—",
    "copyright": "©", "dots": "…", "ldots": "…",
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ϵ",
    "varepsilon": "ε", "zeta": "ζ", "eta": "η", "theta": "θ", "vartheta": "ϑ",
    "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
    "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "upsilon": "υ", "phi": "ϕ",
    "varphi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Upsilon": "Υ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "infty": "∞", "leftrightarrow": "↔", "rightarrow": "→", "leftarrow": "←",
    "to": "→", "times": "×", "cdot": "·", "circ": "∘", "pm": "±", "leq": "≤",
    "geq": "≥", "neq": "≠", "approx": "≈", "ell": "ℓ", "nabla": "∇", "partial": "∂",
}

_SYMBOLS = [
    (r"\&", "&"), (r"\%", "%"), (r"\_", "_"), (r"\$", "$"), (r"\#", "#"),
    (r"---", "—"), (r"--", "–"), (r"``", "“"), (r"''", "”"), (r"~", "\u00a0"),
]

# Private-use markers for superscripts and subscripts; latex_to_html turns
# them into <sup> and <sub> tags after escaping, latex_to_unicode drops them.
_SUP_OPEN, _SUP_CLOSE, _SUB_OPEN, _SUB_CLOSE = "\ue000", "\ue001", "\ue002", "\ue003"
_SCRIPT_TAGS = {_SUP_OPEN: "<sup>", _SUP_CLOSE: "</sup>", _SUB_OPEN: "<sub>", _SUB_CLOSE: "</sub>"}
_SCRIPT_MARK_RE = re.compile(f"[{_SUP_OPEN}-{_SUB_CLOSE}]")

# Symbol accents (\"o, \'{e}) bind to the next letter directly; letter accents
# (\c{c}, \v S) need a brace or a space so that \chi or \url are left alone.
_ACCENT_RE = re.compile(
    r'\\(?:(["\'`^~=.])\s*|([cvuHrkd])(?![A-Za-z])\s*)'
    r"(?:\{(\\[ij]|[A-Za-z])\}|\\([ij])(?![A-Za-z])|([A-Za-z]))"
)
_NAMED_RE = re.compile(r"\\([A-Za-z]+)(?:\{\}|\s+)?")
_MATH_RE = re.compile(r"(?<!\\)\$([^$]*)\$")
_MATH_SCRIPT_RE = re.compile(r"([\^_])\s*(?:\{((?:[^{}]|\{[^{}]*\})*)\}|(\\[A-Za-z]+|[^\s{}]))")
_TEXT_SCRIPT_RE = re.compile(r"\\text(super|sub)script\{([^{}]*)\}")
_TEXT_CMD_RE = re.compile(
    r"\\(?:emph|textbf|textit|textrm|texttt|textsc|textsf|textup|textnormal|text|mbox"
    r"|mathrm|mathbf|mathit|mathsf|mathcal|mathbb|operatorname)\{([^{}]*)\}"
)
_WS_RE = re.compile(r"\s+")
_BIB_ORDER = (
    "author", "editor", "title", "booktitle", "journal", "publisher",
    "school", "institution", "year", "month", "volume", "number",
    "pages", "edition", "note", "url", "doi",
)


@dataclasses.dataclass
class BibEntry:
    """
    Single parsed BibTeX record with lowercased field names and extracted
    four-digit publication year (0 when absent or unparseable).
    """

    entry_type: str
    key: str
    fields: dict[str, str]
    year: int


def _named_symbol(m: re.Match[str]) -> str:
    """Replace a known control word; leave unknown ones untouched."""
    return _NAMED_SYMBOLS.get(m.group(1), m.group(0))


def _convert_math(m: re.Match[str]) -> str:
    """
    Convert the body of an inline $...$ formula: degree signs, marked
    superscripts and subscripts, and named symbols such as Greek letters.
    """
    def _script(sm: re.Match[str]) -> str:
        body = sm.group(2) if sm.group(2) is not None else sm.group(3)
        if sm.group(1) == "^":
            return "°" if body == r"\circ" else f"{_SUP_OPEN}{body}{_SUP_CLOSE}"
        return f"{_SUB_OPEN}{body}{_SUB_CLOSE}"

    return _NAMED_RE.sub(_named_symbol, _MATH_SCRIPT_RE.sub(_script, m.group(1)))


def _convert_latex(text: str) -> str:
    """
    Translate inline math, accent macros, named symbols, punctuation escapes,
    and text-formatting commands to NFC-normalized Unicode with collapsed
    whitespace. Superscripts and subscripts stay marked with private-use
    characters for the caller to render or drop.
    """
    s = _MATH_RE.sub(_convert_math, text.strip())
    s = _TEXT_SCRIPT_RE.sub(
        lambda m: f"{_SUP_OPEN}{m.group(2)}{_SUP_CLOSE}" if m.group(1) == "super" else f"{_SUB_OPEN}{m.group(2)}{_SUB_CLOSE}",
        s,
    )

    def _apply_accent(m: re.Match[str]) -> str:
        base = m.group(3) or m.group(4) or m.group(5)
        base = {r"\i": "i", r"\j": "j"}.get(base, base)
        return unicodedata.normalize("NFC", base + _COMBINING_ACCENTS[m.group(1) or m.group(2)])

    # Accents go first: the tie ~ below would otherwise swallow \~n.
    s = _ACCENT_RE.sub(_apply_accent, s)
    s = _NAMED_RE.sub(_named_symbol, s)
    for old, new in _SYMBOLS:
        s = s.replace(old, new)
    for _ in range(3):
        s2 = _TEXT_CMD_RE.sub(r"\1", s)
        if s2 == s:
            break
        s = s2
    return _WS_RE.sub(" ", s.replace("{", "").replace("}", "")).strip()


def latex_to_unicode(text: str) -> str:
    """
    Translate BibTeX/LaTeX markup to plain NFC-normalized Unicode text.
    Superscripts and subscripts are flattened onto the baseline.
    """
    return _SCRIPT_MARK_RE.sub("", _convert_latex(text))


def latex_to_html(text: str) -> str:
    """
    Translate BibTeX/LaTeX markup to an escaped HTML fragment, rendering
    superscripts and subscripts as <sup> and <sub> elements.
    """
    return _SCRIPT_MARK_RE.sub(lambda m: _SCRIPT_TAGS[m.group(0)], html.escape(_convert_latex(text)))


def parse_bibtex(text: str) -> list[BibEntry]:
    """
    Parse BibTeX source text into BibEntry records.

    Handles @string definitions, standard three-letter month macros, # string
    concatenation, nested braces inside braced or quoted field values, and
    % line comments while ignoring @comment and @preamble blocks.
    """
    entries: list[BibEntry] = []
    strings = dict(MONTH_MACROS)
    n, i = len(text), 0

    def skip_ws() -> None:
        nonlocal i
        while i < n:
            if text[i].isspace():
                i += 1
            elif text[i] == "%":
                nl = text.find("\n", i)
                i = n if nl == -1 else nl + 1
            else:
                break

    def read_delimited(open_ch: str, close_ch: str) -> str:
        nonlocal i
        i += 1
        start, depth = i, 1
        while i < n and depth > 0:
            if text[i] == "\\" and i + 1 < n:
                i += 2
                continue
            if open_ch == close_ch:
                if text[i] == "{":
                    depth += 1
                elif text[i] == "}" and depth > 1:
                    depth -= 1
                elif text[i] == close_ch and depth == 1:
                    val = text[start:i]
                    i += 1
                    return val
            else:
                if text[i] == open_ch:
                    depth += 1
                elif text[i] == close_ch:
                    depth -= 1
            i += 1
        return text[start : i - (1 if open_ch != close_ch else 0)]

    def read_value() -> str:
        nonlocal i
        parts: list[str] = []
        while True:
            skip_ws()
            if i >= n:
                break
            if text[i] == "{":
                parts.append(read_delimited("{", "}"))
            elif text[i] == '"':
                parts.append(read_delimited('"', '"'))
            else:
                start = i
                while i < n and text[i] not in ",}#)\r\n \t":
                    i += 1
                tok = text[start:i]
                parts.append(strings.get(tok.lower(), tok))
            skip_ws()
            if i < n and text[i] == "#":
                i += 1
                continue
            break
        return "".join(parts)

    def read_word(stop: str) -> str:
        nonlocal i
        start = i
        while i < n and text[i] not in stop:
            i += 1
        return text[start:i]

    while (at := text.find("@", i)) != -1:
        i = at + 1
        etype = read_word("{(\r\n \t").strip().lower()
        skip_ws()
        if i >= n or text[i] not in "{(":
            continue
        open_ch, close_ch = text[i], ("}" if text[i] == "{" else ")")
        if etype in ("comment", "preamble"):
            read_delimited(open_ch, close_ch)
            continue
        i += 1
        skip_ws()
        if etype == "string":
            k = read_word("= \t\r\n" + close_ch).strip().lower()
            skip_ws()
            if i < n and text[i] == "=":
                i += 1
                strings[k] = read_value()
            read_word(close_ch)
            i += i < n
            continue

        key = read_word(", \t\r\n" + close_ch).strip()
        skip_ws()
        if i < n and text[i] == ",":
            i += 1
        fields: dict[str, str] = {}
        while i < n:
            skip_ws()
            if i >= n or text[i] == close_ch:
                i += i < n
                break
            if text[i] == ",":
                i += 1
                continue
            fname = read_word("=, \t\r\n" + close_ch).strip().lower()
            skip_ws()
            if i < n and text[i] == "=":
                i += 1
                val = read_value()
                if fname:
                    fields[fname] = val
            else:
                read_word("," + close_ch)
            skip_ws()
            if i < n and text[i] == ",":
                i += 1

        if key and fields:
            ym = re.search(r"\b(19\d\d|20\d\d)\b", fields.get("year", ""))
            entries.append(BibEntry(etype, key, fields, int(ym.group(1)) if ym else 0))

    return entries


def _is_braced_group(text: str) -> bool:
    """
    Tell whether text is one brace group from its first to its last
    character, which BibTeX treats as a literal name not to be split.
    """
    if not (text.startswith("{") and text.endswith("}")):
        return False
    depth = 0
    for pos, ch in enumerate(text):
        depth += (ch == "{") - (ch == "}")
        if depth == 0:
            return pos == len(text) - 1
    return False


def format_authors(raw: str) -> str:
    """
    Split a BibTeX author field on top-level `and` separators and format
    each name with initials before the surname (e.g., `F. M. Last, F. Last2`).
    """
    authors, buf, depth = [], [], 0
    for tok in re.split(r"(\s+)", raw.strip()):
        if depth == 0 and tok.lower() == "and":
            if part := "".join(buf).strip():
                authors.append(part)
            buf = []
            continue
        depth += tok.count("{") - tok.count("}")
        buf.append(tok)
    if last_part := "".join(buf).strip():
        authors.append(last_part)

    out: list[str] = []
    for author in authors:
        clean = latex_to_unicode(author)
        if not clean:
            continue
        if _is_braced_group(author):
            out.append(clean)
            continue
        if clean.lower() == "others":
            out.append("et al.")
            continue
        if "," in clean:
            parts = [p.strip() for p in clean.split(",")]
            last, firsts = parts[0], parts[1] if len(parts) > 1 else ""
            jr = f", {parts[2]}" if len(parts) > 2 and parts[2] else ""
        else:
            words = clean.split()
            if len(words) == 1:
                out.append(words[0])
                continue
            last, firsts, jr = words[-1], " ".join(words[:-1]), ""

        initials = [
            "-".join(f"{t[0]}." for t in tok.split("-") if t) if "-" in tok else f"{tok[0]}."
            for tok in firsts.split() if tok
        ]
        out.append(f"{' '.join(initials)} {last}{jr}".strip())
    return ", ".join(out)


def _clean_doi(raw: str) -> str:
    """Strip any leading doi.org URL prefix from a DOI field value."""
    return re.sub(r"^https?://(?:dx\.)?doi\.org/", "", raw.strip(), flags=re.IGNORECASE)


def _format_bibtex_block(entry: BibEntry) -> str:
    """
    Format a BibEntry back into a canonical BibTeX block for the expandable
    BibTeX panel.
    """
    present = [(k, entry.fields[k].strip()) for k in _BIB_ORDER if entry.fields.get(k, "").strip()]
    body = ",\n".join(
        f"  {k:<10} = {{{_clean_doi(v) if k == 'doi' else v}}}" for k, v in present
    )
    return f"@{entry.entry_type}{{{entry.key},\n{body}\n}}"


def _render_svg_chart(year_counts: dict[int, int], incomplete_years: int) -> str:
    """
    Render an inline SVG bar chart of publication counts per year. The last
    incomplete_years bars are shaded gray to indicate ongoing data collection.
    """
    if not year_counts:
        return ""

    first_y, last_y = min(year_counts), max(year_counts)
    years = list(range(first_y, last_y + 1))
    counts = [year_counts.get(y, 0) for y in years]
    max_c = max(counts) or 1
    step = 50 if max_c > 100 else (20 if max_c > 40 else 10)
    y_max = ((max_c + step - 1) // step) * step

    w, h, pad_l, pad_r, pad_t, pad_b = 680, 360, 54, 20, 24, 52
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    slot_w = pw / len(years)
    bar_w = max(4.0, slot_w * 0.72)

    svg = [
        '<div class="pub-chart-wrap">',
        f'<svg viewBox="0 0 {w} {h}" width="100%" style="max-width:{w}px;height:auto;" '
        'role="img" aria-label="Known deal.II publications per year" xmlns="http://www.w3.org/2000/svg">',
        "<style>.pa{stroke:#888;stroke-width:1}.pg{stroke:#e0e0e0;stroke-width:1}"
        ".pl{font-family:Roboto,system-ui,sans-serif;font-size:11px;fill:#555}"
        ".pb{fill:#3f6fa6}.pi{fill:#b0bec5}.pb:hover,.pi:hover{opacity:.8}</style>",
    ]
    for t in range(6):
        val = int(round(y_max * t / 5))
        y = pad_t + ph - ph * t / 5
        svg.append(f'<line class="pg" x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}"/>')
        svg.append(f'<text class="pl" x="{pad_l - 8}" y="{y + 4:.1f}" text-anchor="end">{val}</text>')
    svg.append(f'<line class="pa" x1="{pad_l}" y1="{pad_t}" x2="{pad_l}" y2="{pad_t + ph}"/>')
    svg.append(f'<line class="pa" x1="{pad_l}" y1="{pad_t + ph}" x2="{w - pad_r}" y2="{pad_t + ph}"/>')

    cutoff = last_y - incomplete_years + 1
    label_every = 2 if len(years) > 16 else 1
    for idx, (yr, cnt) in enumerate(zip(years, counts)):
        bh = (cnt / y_max) * ph
        x = pad_l + idx * slot_w + (slot_w - bar_w) / 2
        cls = "pi" if (incomplete_years > 0 and yr >= cutoff) else "pb"
        svg.append(
            f'<rect class="{cls}" x="{x:.1f}" y="{pad_t + ph - bh:.1f}" '
            f'width="{bar_w:.1f}" height="{bh:.1f}"><title>{yr}: {cnt} publications</title></rect>'
        )
        if idx % label_every == 0 or idx == len(years) - 1:
            svg.append(
                f'<text class="pl" x="{pad_l + (idx + 0.5) * slot_w:.1f}" '
                f'y="{pad_t + ph + 16}" text-anchor="middle">{yr}</text>'
            )

    note = " (Gray bars: incomplete data.)" if incomplete_years > 0 else ""
    svg.append(f'<text class="pl" x="{pad_l + pw / 2:.1f}" y="{h - 10}" text-anchor="middle">Year</text></svg>')
    svg.append(f'<p class="pub-total">Known publications using deal.II. Total: <b>{sum(counts)}</b>.{note}</p></div>')
    return "\n".join(svg)


def _render_entry_html(entry: BibEntry, idx: int) -> str:
    """
    Render one publication row and its hidden toggleable detail rows
    (Abstract, Review, and BibTeX).
    """
    f = entry.fields
    esc = lambda key: latex_to_html(f[key])
    eid = f"pub-{idx}"
    authors = html.escape(format_authors(f.get("author") or f.get("editor") or ""))
    title = latex_to_html(f.get("title", ""))

    venue_parts: list[str] = []
    if f.get("journal"):
        venue_parts.append(f"<em>{esc('journal')}</em>")
    if f.get("booktitle"):
        venue_parts.append(f"In: <em>{esc('booktitle')}</em>")
    if f.get("howpublished"):
        venue_parts.append(esc("howpublished"))
    if f.get("school"):
        kind = {"phdthesis": "PhD thesis", "mastersthesis": "Master's thesis"}.get(entry.entry_type, "Thesis")
        venue_parts.append(f"{kind}, {esc('school')}")
    for key in ("institution", "publisher", "address"):
        if f.get(key):
            venue_parts.append(esc(key))
    if f.get("volume"):
        vol = esc("volume")
        venue_parts.append(f"vol. {vol}({esc('number')})" if f.get("number") else f"vol. {vol}")
    elif f.get("number"):
        venue_parts.append(f"no. {esc('number')}")
    if f.get("pages"):
        venue_parts.append(f"pp. {esc('pages')}")
    if f.get("year"):
        venue_parts.append(esc("year"))

    venue = ", ".join(venue_parts)
    if f.get("note"):
        venue = f"{venue} ({esc('note')})" if venue else f"({esc('note')})"
    if venue:
        venue += "."

    links: list[str] = []
    details: list[str] = []
    for field, prefix, label in (("abstract", "abs", "Abstract"), ("review", "rev", "Review")):
        if f.get(field, "").strip():
            links.append(f'[<a href="#" data-toggle="{prefix}-{eid}">{label}</a>]')
            details.append(
                f'<tr id="{prefix}-{eid}" class="pub-detail pub-hidden"><td><b>{label}:</b> {esc(field)}</td></tr>'
            )

    links.append(f'[<a href="#" data-toggle="bib-{eid}">BibTeX</a>]')
    details.append(
        f'<tr id="bib-{eid}" class="pub-detail pub-hidden">'
        f"<td><b>BibTeX:</b><pre>{html.escape(_format_bibtex_block(entry))}</pre></td></tr>"
    )

    if f.get("doi", "").strip():
        href = html.escape(f"https://doi.org/{_clean_doi(f['doi'])}", quote=True)
        links.append(f'[<a href="{href}" target="_blank" rel="noopener">DOI</a>]')
    for field, label in (("url", "URL"), ("preprint", "Preprint")):
        if f.get(field, "").strip():
            href = html.escape(f[field].strip(), quote=True)
            links.append(f'[<a href="{href}" target="_blank" rel="noopener">{label}</a>]')

    head_row = (
        f'<tr id="{html.escape(entry.key, quote=True)}" class="pub-entry" data-year="{entry.year}"><td>'
        f'<div class="pub-authors">{authors}</div>'
        f'<div class="pub-title"><b>{title}</b></div>'
        f'<div class="pub-venue">{venue}</div>'
        f'<div class="pub-links">{" ".join(links)}</div>'
        "</td></tr>"
    )
    return "\n".join([head_row, *details])


_STYLE_AND_SCRIPT = """
<style>
.pub-chart-wrap{text-align:center;margin:1.2rem 0 1.6rem}.pub-total{margin-top:.4rem}
.pub-search{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:1rem 0 1.2rem;padding:.75rem 1rem;border:1px solid var(--md-default-fg-color--lightest,#ddd);border-radius:4px}
.pub-search input[type=search]{flex:1 1 18rem;padding:.4rem .6rem;font-size:.9rem;border:1px solid var(--md-default-fg-color--lighter,#999);border-radius:3px;background:var(--md-default-bg-color,#fff);color:inherit}
.pub-search button{padding:.4rem .8rem;font-size:.85rem;cursor:pointer;border:1px solid var(--md-default-fg-color--lighter,#999);border-radius:3px;background:transparent;color:inherit}
.pub-stat{font-size:.85rem;color:var(--md-default-fg-color--light,#666)}
.pub-years-nav{display:flex;flex-wrap:wrap;gap:.4rem .7rem;margin:.5rem 0 1.2rem;font-size:.85rem}
#qs_table{width:100%;border-collapse:collapse}
#qs_table tr.pub-year-row td{padding:1.2rem 0 .3rem;border-bottom:2px solid var(--md-default-fg-color--lightest,#ddd)}
#qs_table tr.pub-year-row h3{margin:0}
#qs_table tr.pub-entry td{padding:.65rem 0;border-bottom:1px solid var(--md-default-fg-color--lightest,#eee)}
.pub-links{margin-top:.25rem;font-size:.85rem}
.pub-detail td{padding:.6rem .8rem;background:var(--md-code-bg-color,#f6f8fa);border-bottom:1px solid var(--md-default-fg-color--lightest,#ddd);font-size:.85rem}
.pub-detail pre{margin:.4rem 0 0;overflow-x:auto}.pub-hidden{display:none}
</style>
<script>
(function(){
  var table=document.getElementById("qs_table"),field=document.getElementById("qs_field"),
      resetBtn=document.getElementById("pub_reset"),stat=document.getElementById("pub_stat");
  if(!table||!field)return;
  var entries=[].slice.call(table.querySelectorAll("tr.pub-entry")),
      yearRows=[].slice.call(table.querySelectorAll("tr.pub-year-row"));
  var index=entries.map(function(row){
    var details=[],sib=row.nextElementSibling;
    while(sib&&sib.classList.contains("pub-detail")){details.push(sib);sib=sib.nextElementSibling;}
    var text=(row.textContent+" "+row.id+" "+details.map(function(d){return d.textContent;}).join(" ")).toLowerCase();
    return{row:row,year:row.getAttribute("data-year"),details:details,text:text};
  });
  table.addEventListener("click",function(ev){
    var a=ev.target.closest("a[data-toggle]");if(!a)return;ev.preventDefault();
    var t=document.getElementById(a.getAttribute("data-toggle"));if(t)t.classList.toggle("pub-hidden");
  });
  function updateStat(n){stat.textContent=n===entries.length?"Showing all "+n+" publications":"Showing "+n+" of "+entries.length+" publications";}
  var timer=null;
  function applyFilter(){
    var terms=field.value.trim().toLowerCase().split(/\\s+/).filter(Boolean),vis={},shown=0;
    index.forEach(function(it){
      var ok=terms.every(function(t){return it.text.indexOf(t)!==-1;});
      it.row.classList.toggle("pub-hidden",!ok);
      if(ok){vis[it.year]=true;shown++;}else{it.details.forEach(function(d){d.classList.add("pub-hidden");});}
    });
    yearRows.forEach(function(r){r.classList.toggle("pub-hidden",!vis[r.getAttribute("data-year")]);});
    updateStat(shown);
  }
  field.addEventListener("input",function(){clearTimeout(timer);timer=setTimeout(applyFilter,120);});
  if(resetBtn)resetBtn.addEventListener("click",function(){field.value="";applyFilter();field.focus();});
  updateStat(entries.length);
})();
</script>
"""


def render_publications_html(repo_dir: Path, incomplete_years: int = 2) -> str:
    """
    Parse every publications-YYYY.bib file in repo_dir, sort entries newest
    year first, and return the complete HTML fragment containing the SVG bar
    chart, quick-search controls, year index, entry table, and inline
    CSS/JavaScript.
    """
    entries: list[BibEntry] = []
    for bib_file in sorted(repo_dir.glob("publications-[0-9][0-9][0-9][0-9].bib")):
        entries.extend(parse_bibtex(bib_file.read_text(encoding="utf-8", errors="replace")))
    entries.sort(key=lambda e: (-e.year, e.fields.get("author", "").lower(), e.key.lower()))

    year_counts = Counter(e.year for e in entries if e.year > 0)
    years_desc = sorted(year_counts, reverse=True)

    parts = [
        _render_svg_chart(dict(year_counts), incomplete_years),
        '<div class="pub-search"><label for="qs_field"><b>Search:</b></label>'
        '<input id="qs_field" type="search" placeholder="Filter by author, title, journal, year, BibTeX key...">'
        '<button id="pub_reset" type="button">Reset</button><span id="pub_stat" class="pub-stat"></span></div>',
    ]
    if years_desc:
        nav = " ".join(f'<a href="#year-{y}">{y}</a>' for y in years_desc)
        parts.append(f'<div class="pub-years-nav"><b>Jump to year:</b> {nav}</div>')

    parts.append('<table id="qs_table"><tbody>')
    cur_year: int | None = None
    for idx, entry in enumerate(entries):
        if entry.year != cur_year:
            cur_year = entry.year
            lbl = str(cur_year) if cur_year > 0 else "Other"
            parts.append(
                f'<tr id="year-{lbl}" class="pub-year-row" data-year="{cur_year}">'
                f"<td><h3>{lbl} ({year_counts.get(cur_year, 0)})</h3></td></tr>"
            )
        parts.append(_render_entry_html(entry, idx))
    parts.append("</tbody></table>")
    parts.append(_STYLE_AND_SCRIPT)
    return "\n".join(parts)


def get_publications_fragment(cfg: Config) -> str:
    """
    Return the publication list HTML fragment for the MkDocs hook, using a
    per-commit cache file under publications.cache_dir. Returns an admonition
    placeholder if publications are disabled or the checkout is missing.
    """
    if not cfg["publications"]["enabled"]:
        return (
            '<div class="admonition info"><p class="admonition-title">Publication list disabled</p>'
            "<p>This local build has <code>publications.enabled = false</code>. "
            "Run <code>make setup</code> or enable <code>[publications]</code> in "
            "<code>website.toml</code> to generate the full publication list from "
            '<a href="https://github.com/dealii/publication-list">dealii/publication-list</a>.</p></div>'
        )

    repo_dir = cfg.path("publications", "path")
    if not repo_dir.is_dir():
        return (
            '<div class="admonition warning"><p class="admonition-title">Publication list repository not found</p>'
            f"<p>Expected checkout at <code>{html.escape(str(repo_dir))}</code>. "
            "Run <code>make setup</code> to clone it.</p></div>"
        )

    try:
        head = git_head(repo_dir)
    except Exception:
        head = "nogit"

    incomplete = max(0, int(cfg["publications"]["incomplete_years"]))
    cache_dir = cfg.path("publications", "cache_dir")
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{head}-inc{incomplete}.html"
    if cache_file.is_file():
        return cache_file.read_text(encoding="utf-8")

    rendered = render_publications_html(repo_dir, incomplete)
    tmp = cache_file.with_suffix(".tmp")
    tmp.write_text(rendered, encoding="utf-8")
    tmp.replace(cache_file)
    for old in cache_dir.glob("*.html"):
        if old != cache_file:
            old.unlink(missing_ok=True)
    return rendered
