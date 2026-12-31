# website_builder

`website_builder` builds, updates, and serves the deal.II website from a
single checkout of this repository. The same commands run locally and in
production.

## Modules

| Module | Responsibility |
|---|---|
| `cli.py` | Argument parsing, interactive and non-interactive `setup`, and command dispatch (`check`, `setup`, `build`, `update`, `serve`). |
| `config.py` | Merging `defaults.toml` with an override TOML file, path resolution, validation, `flock` locking, and atomic symlink replacement. |
| `git_utils.py` | Subprocess wrappers for cloning, querying `HEAD` and tags, and hard-resetting managed checkouts to `origin/<branch>`. |
| `site.py` | Staged `mkdocs build`, static `/downloads/` tree generation, atomic `site/current` publishing, old-build pruning, and locked `update_all`. |
| `mkdocs_hook.py` | MkDocs hooks (`on_page_markdown` and `on_post_build`) that inject the publication list and release history, link external trees into each staged build, and point links to trees that are not available locally at `site.fallback_url`. |
| `releases.py` | Release history generated from the `vX.Y.Z` tags of `repos/dealii`, linking each `X.Y` series to its newest directory under `documentation/`. |
| `publications.py` | Pure-Python BibTeX parser, LaTeX-to-Unicode converter, SVG chart renderer, and HTML/JS generator for `dealii/publication-list`. |
| `downloads.py` | Recursive static `index.html` generator, file symlinker, and directory-tree fingerprinter for `/downloads/`. |
| `docs.py` | Optional pinned MathJax and Doxygen downloads with SHA-256 verification, `vX.Y.Z` release tag detection, and CMake/Ninja Doxygen builds for releases and `developer`. |
| `server.py` | Threaded local HTTP preview server for `site/current` with the same 301 redirects configured in `apache/website.conf.in`. |

## Configuration and paths

All settings have defaults in `defaults.toml` at the repository root. Local
or server overrides live in `website.toml` (gitignored), or in a file passed
via `--config` or `DEALII_WEBSITE_CONFIG`. Relative paths in configuration
are resolved against the repository root.

`build_site` passes `DEALII_WEBSITE_ROOT` and `DEALII_WEBSITE_CONFIG` into
the `mkdocs` subprocess environment so that `mkdocs_hook.py` reads the exact
same configuration as the CLI.

## Publishing and concurrency

Every site build writes into a fresh `site/build-<timestamp>` directory and
exposes it by atomically renaming a temporary symlink over `site/current`
(`atomic_symlink`). Previous builds beyond `site.keep_builds` are removed
after the swap. Developer documentation uses the same pattern under
`documentation/.staging/developer-<timestamp>` and `documentation/developer`.

`update_all` holds a non-blocking exclusive lock on `.locks/update.lock`. If
a timer tick fires while an earlier update is still running, the second
process exits with status 0 without modifying any state.

## Update order and fault isolation

`website build` operates strictly on local files. It renders the static site
and links existing directories under `repos/large_assets`, `documentation/`,
and `mathjax/`.

Root-relative links (`href` and `src`) whose first path segment belongs to an
optional tree that the build does not provide are rewritten in the finished
page HTML to the same path on `site.fallback_url`. `external_trees` in
`mkdocs_hook.py` decides what is provided, by presence rather than by
component flag, so a documentation version that is missing locally also falls
back. A build that provides every tree is left untouched.

`website update` runs documentation first when `documentation.enabled` is
true: it installs the pinned MathJax and Doxygen (each unless its
`*_download` option is false, in which case web-based MathJax and the system
`doxygen` are used), updates `repos/dealii` and
`repos/code-gallery`, builds the highest strict `vX.Y.Z` tag once via a
detached git worktree if `documentation/X.Y.Z` is missing (updating
`documentation/current`), and rebuilds `documentation/developer` when the
checked-out revisions or the toolchain (Doxygen pin, CMake arguments) differ from those recorded in
`cache/developer-docs.revision` after the last successful build, so a failed
build is retried on the next run. Any exception in the documentation step is logged and
recorded, but `update_all` still proceeds to pull `large_assets` and
`publication-list` (when enabled) and `website` (when configured), rebuilding `site/current`
if any input or state fingerprint changed. It returns exit code 1 at the end
so systemd logs the documentation failure without freezing static site
updates.

## Caching and static assets

Publication HTML is cached under `cache/publications/<git-sha>-inc<N>.html`
keyed by the `HEAD` commit of `repos/publication-list` and
`publications.incomplete_years`, avoiding repeated BibTeX parsing during
local site rebuilds.

Tarballs under `downloads.tarballs_dir` are not copied into `site/`;
`generate_downloads_tree` creates static `index.html` files for every
subdirectory and symlinks each archive file. `fingerprint_tarballs` hashes
relative paths, file sizes, and modification times so `update_all` detects
changes without reading archive contents.
