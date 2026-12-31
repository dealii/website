# The deal.II Website

Static website, publication list, downloads mirror index, and Doxygen
documentation builder for [dealii.org](https://www.dealii.org/).

Everything runs directly from a checkout of this repository. Runtime
directories (`.venv`, `bin`, `repos`, `mathjax`, `tools`, `documentation`, `site`,
`cache`) are ignored by git.

## Quick start (local preview)

Needs Python 3.11 or newer (`uv` is used automatically if installed, otherwise
standard `python3 -m venv`).

Required tools on Debian and Ubuntu (the second line is only needed for the
documentation builder):

```sh
apt install git make python3 python3-venv \
            cmake ninja-build graphviz perl g++
```

Doxygen itself is downloaded as a pinned upstream binary; install the
`doxygen` package as well if you set `documentation.doxygen_download = false`.

```sh
make setup    # creates .venv, asks which optional components to enable, writes website.toml
make build    # builds into site/current
make serve    # serves http://127.0.0.1:8000/ (including historic .html redirects)
```

For a non-interactive minimal local build (static website only):

```sh
make
bin/website setup --non-interactive
make build
make serve
```

## Configuration

All settings and their defaults are documented in [`defaults.toml`](defaults.toml).
Local or server-specific overrides go into `website.toml` (created by
`make setup`). To inspect the active configuration and check for problems:

```sh
make check
# or:
bin/website check
```

## Subcommands

`bin/website [--config FILE] <command>`:

| Command | Description |
|---|---|
| `check` | Validate configuration and print all effective settings. |
| `setup` | Interactively (or via `--non-interactive`) configure `website.toml` and bootstrap repos/MathJax/Doxygen. |
| `build` | Build the static site from current local files without pulling git repos or running Doxygen; atomically swaps `site/current`. |
| `update` | Pull configured repos, update MathJax and Doxygen / latest `vX.Y.Z` release docs (if missing) / `developer` docs (if enabled, fault-isolated), and rebuild `site/current` if anything changed. |
| `serve` | Serve `site/current` locally (with the historic `.html` redirects). |

## Optional components

Every component below is off by default. Root-relative links into a tree
that a build does not provide (`/large_assets/`, `/developer/`, `/downloads/`,
...) are pointed at `site.fallback_url` (`https://www.dealii.org`) instead, so
a minimal local build has no dead links.

- **Large assets** (`[large_assets]`): clones `dealii/website-large_assets`
  (about 1 GB) into `repos/large_assets` and keeps it updated. Symlinked at
  `/large_assets/`, with release papers, workshop directories, `reports`,
  `images`, and `logo` auto-discovered and symlinked at the site root.
- **Publication list** (`[publications]`): clones `dealii/publication-list`
  into `repos/publication-list` and generates the publications page (static SVG
  bar chart + interactive client-side search and expandable BibTeX/abstracts)
  directly in Python, cached by git commit.
- **Downloads mirror** (`[downloads]`): points at an existing tarballs
  directory (including subdirectories) and generates static `index.html` pages
  and file symlinks under `/downloads/`.
- **Documentation** (`[documentation]`): manages a pinned local copy of
  MathJax 2.7.9 at `/mathjax/` (`mathjax_download`) and a pinned Doxygen
  binary in `tools/doxygen` (`doxygen_download`), clones `dealii` and
  `code-gallery`,
  auto-detects the latest `vX.Y.Z` release tag and builds it once if its
  directory is missing (linking `current` to it), and updates `developer`
  atomically. Any pre-existing `X.Y.Z` directories unpacked under
  `documentation/` are auto-discovered and left untouched. The release
  history page is generated from the `vX.Y.Z` tags of the `dealii` checkout
  and links each `X.Y` series to its newest `documentation/X.Y.*` directory.

## Production deployment (Apache + systemd)

`make` (or `make templates`) renders `bin/website.conf` and
`bin/website-update.{service,timer}` for the current directory, its owner,
and the configured `site.host`.

Apache (needs `rewrite`, `deflate`, `filter`, `headers`):

```sh
cp bin/website.conf /etc/apache2/sites-available/
a2enmod rewrite deflate filter headers
a2ensite website
systemctl reload apache2
```

systemd timer (copy rather than symlink):

```sh
cp bin/website-update.service bin/website-update.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now website-update.timer
```

## Notes

- To add to the timeline, access this Google spreadsheet (request write access):
  <https://docs.google.com/spreadsheets/d/1FYT2_aIxZT4VFJeJDrqAu5out9HwCDwsxWU299e5hlk/edit?gid=0#gid=0>
  (generated with <https://timeline.knightlab.com/#help>).
