## -----------------------------------------------------------------------------
##
## SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception OR LGPL-2.1-or-later
## Copyright (C) 2012 - 2023 by the deal.II authors
##
## This file is part of the deal.II library.
##
## Detailed license information governing the source code and contributions
## can be found in LICENSE.md and CONTRIBUTING.md at the top level directory.
##
## -----------------------------------------------------------------------------

## -----------------------------------------------------------------------------
##
## Builds the local Python environment, installs the website builder CLI into
## bin/, and renders the Apache and systemd configuration files for this
## directory and its owner.
##
## -----------------------------------------------------------------------------

PYTHON ?= python3
VENV := .venv
OWNER := $(shell stat -c %U .)
OWNER_HOME := $(shell getent passwd $(OWNER) | cut -d: -f6)
TEMPLATES := $(wildcard apache/*.in systemd/*.in)

# Read host from website.toml if present, otherwise defaults.toml.
HOST ?= $(shell $(PYTHON) -c 'import os, tomllib; \
  print(next((h for f in ("website.toml", "defaults.toml") if os.path.exists(f) \
              and (h := tomllib.load(open(f, "rb")).get("site", {}).get("host"))), "www.dealii.org"))')

.PHONY: all venv templates setup check build update serve clean

all: venv templates

venv: $(VENV)/bin/website
	@mkdir -p bin
	@ln -sf "$(CURDIR)/$(VENV)/bin/website" bin/website

$(VENV)/bin/website: pyproject.toml
	@if command -v uv >/dev/null 2>&1; then \
	  uv venv --allow-existing $(VENV) && \
	  uv pip install --python $(VENV)/bin/python -e .; \
	else \
	  $(PYTHON) -m venv $(VENV) && \
	  $(VENV)/bin/pip install --upgrade pip && \
	  $(VENV)/bin/pip install -e .; \
	fi

templates:
	@mkdir -p bin
	@for file in $(TEMPLATES); do \
	  sed 's|@DIRECTORY@|$(CURDIR)|g; s|@USER@|$(OWNER)|g; s|@HOME@|$(OWNER_HOME)|g; s|@HOST@|$(HOST)|g' \
	    "$$file" > "bin/$$(basename "$$file" .in)" || exit 1; \
	done
	@echo "Rendered Apache and systemd templates in bin/ for HOST=$(HOST)"

setup: venv
	@bin/website setup
	@$(MAKE) templates

check: venv
	@bin/website check

build: venv
	@bin/website build

update: venv
	@bin/website update

serve: venv
	@bin/website serve

clean:
	rm -rf $(VENV) bin/website bin/website.conf bin/website-*.service bin/website-*.timer
