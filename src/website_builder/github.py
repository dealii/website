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

"""Number of stars on GitHub, so that visitors do not have to ask GitHub for it."""

from __future__ import annotations

import json
import urllib.request


def count_stars(repo_name: str) -> str | None:
    """Return the number of stars, such as "1.8k", or None if GitHub does not answer."""
    try:
        with urllib.request.urlopen(f"https://api.github.com/repos/{repo_name}", timeout=5) as response:
            stars = json.load(response)["stargazers_count"]
    except (OSError, ValueError, KeyError) as error:
        print(f"-- no number of stars from GitHub: {error}")
        return None
    return f"{stars / 1000:.1f}k" if stars >= 1000 else str(stars)
