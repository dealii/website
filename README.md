# The deal.II Website

This repository contains the source of [dealii.org](https://dealii.org/) and a
tool, `website`, that builds and updates the website: static pages, the
publication list, the downloads index, and the Doxygen documentation.

## Quick start

Python 3.11 or newer is required. On Debian and Ubuntu, install the following
packages; the second line is only needed to build the documentation:

```sh
apt install git make python3 python3-venv \
            cmake ninja-build graphviz perl g++
```

Then build the website and serve it at <http://127.0.0.1:8000/>:

```sh
make setup    # asks which components to enable, writes website.toml
make build
make serve
```

## Configuration

Settings and their defaults are documented in [`defaults.toml`](defaults.toml);
`website.toml` overrides them. All components below are disabled by default.
Links into a disabled component, such as `/large_assets/` or `/developer/`,
point at <https://dealii.org/> instead.

- `[large_assets]`: images, papers, and workshop material from
  [website-large_assets](https://github.com/dealii/website-large_assets).
- `[publications]`: the list of publications that use deal.II, generated from
  [publication-list](https://github.com/dealii/publication-list).
- `[downloads]`: index pages for a local directory of release tarballs.
- `[documentation]`: Doxygen documentation of the latest release (`/current/`)
  and of the development version (`/developer/`), and the release history page.
  To serve older releases, unpack their documentation into `documentation/X.Y.Z`.
  Doxygen and MathJax are downloaded unless disabled.

## Commands

`bin/website [--config FILE] COMMAND`, or `make COMMAND`:

| Command | Description |
|---|---|
| `setup` | Write `website.toml` and fetch what the enabled components need. See `bin/website setup --help` for non-interactive use. |
| `check` | Print all settings and report problems. |
| `build` | Build the website from local files. |
| `update` | Update all repositories and the documentation, and rebuild the website if anything changed. |
| `serve` | Serve the website locally. |

Each build goes into a new directory, and the symlink `site/current` is switched
to it at the end. The development documentation works the same way. If building
the documentation fails, `update` still updates the website, exits with status 1,
and tries again on its next run.

## Deployment

`make` renders the Apache and systemd configuration for this directory, its
owner, and `site.host` into `bin/`. Install it with:

```sh
cp bin/website.conf /etc/apache2/sites-available/
a2enmod rewrite deflate filter headers
a2ensite website
systemctl restart apache2

cp bin/website-update.service bin/website-update.timer /etc/systemd/system/
systemctl daemon-reload
systemctl enable --now website-update.timer
```

## Notes

- To add to the timeline, access this Google spreadsheet (request write access):
  <https://docs.google.com/spreadsheets/d/1FYT2_aIxZT4VFJeJDrqAu5out9HwCDwsxWU299e5hlk/edit?gid=0#gid=0>
  (generated with <https://timeline.knightlab.com/#help>).
