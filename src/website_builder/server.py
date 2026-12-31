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

"""Local HTTP server for previewing the built website."""

from __future__ import annotations

import functools
import http.server
from pathlib import Path

# Keep in sync with apache/website.conf.in.
REDIRECTS = {
    "/authors.html": "/community/team/",
    "/download.html": "/current_release/download/",
    "/downloads.html": "/current_release/download/",
    "/publications.html": "/community/publications/",
    "/code-gallery.html": "/gallery_applications/code_gallery/",
}


class _Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        """Redirect historic URLs. The base class calls this for GET and HEAD."""
        target = REDIRECTS.get(self.path.split("?", 1)[0])
        if target is None:
            return super().send_head()
        self.send_response(301)
        self.send_header("Location", target)
        self.end_headers()
        return None


def serve_site(directory: Path, host: str, port: int) -> None:
    """Serve directory until interrupted."""
    handler = functools.partial(_Handler, directory=directory)
    with http.server.ThreadingHTTPServer((host, port), handler) as server:
        print(f"Serving {directory} at http://{host}:{port}/ (Ctrl+C to stop)")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")
