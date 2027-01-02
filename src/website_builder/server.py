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

from .redirects import find_redirect


class _Handler(http.server.SimpleHTTPRequestHandler):
    def send_head(self):
        """Redirect old addresses. The base class calls this for GET and HEAD."""
        redirect = find_redirect(self.path.split("?", 1)[0], Path(self.directory))
        if redirect is None:
            return super().send_head()
        target, status = redirect
        self.send_response(status)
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
