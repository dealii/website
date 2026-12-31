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

"""Local HTTP server for previewing site/current with production redirects."""

from __future__ import annotations

import functools
import http.server
from pathlib import Path

# Keep in sync with apache/website.conf.in
HISTORIC_REDIRECTS: dict[str, str] = {
    "/authors.html": "/community/team/",
    "/download.html": "/current_release/download/",
    "/downloads.html": "/current_release/download/",
    "/publications.html": "/community/publications/",
    "/code-gallery.html": "/gallery_applications/code_gallery/",
}


class WebsiteRequestHandler(http.server.SimpleHTTPRequestHandler):
    """
    Static file handler that applies the historic .html redirects before
    delegating to SimpleHTTPRequestHandler.
    """

    def _maybe_redirect(self) -> bool:
        """
        Send a 301 redirect if the request path matches HISTORIC_REDIRECTS
        and return True; otherwise return False.
        """
        target = HISTORIC_REDIRECTS.get(self.path.split("?", 1)[0])
        if target is None:
            return False
        self.send_response(301)
        self.send_header("Location", target)
        self.end_headers()
        return True

    def do_GET(self) -> None:
        """Handle GET requests with historic redirects."""
        if not self._maybe_redirect():
            super().do_GET()

    def do_HEAD(self) -> None:
        """Handle HEAD requests with historic redirects."""
        if not self._maybe_redirect():
            super().do_HEAD()


def serve_site(site_root: Path, host: str, port: int) -> None:
    """Start a threaded HTTP server serving site_root until interrupted."""
    if not site_root.exists():
        raise FileNotFoundError(f"Built site not found at {site_root}. Run `make build` first.")
    handler = functools.partial(WebsiteRequestHandler, directory=str(site_root))
    server = http.server.ThreadingHTTPServer((host, port), handler)
    print(f"Serving {site_root} at http://{host}:{port}/ (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
