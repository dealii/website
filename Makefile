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
## Installs the website builder into .venv and bin/, and renders the Apache and
## systemd configuration for this directory and its owner.
##
## -----------------------------------------------------------------------------

PYTHON ?= python3
VENV := .venv
OWNER := $(shell stat -c %U .)
OWNER_HOME := $(shell getent passwd $(OWNER) | cut -d: -f6)
TEMPLATES := $(wildcard apache/*.in systemd/*.in)

HOST ?= $(shell PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 $(PYTHON) -c \
  'from website_builder.config import load_config; print(load_config()["site"]["host"])')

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
	@PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 $(PYTHON) -m website_builder.redirects > bin/redirects.conf
	@for file in $(TEMPLATES); do \
	  sed -e 's|@DIRECTORY@|$(CURDIR)|g; s|@USER@|$(OWNER)|g; s|@HOME@|$(OWNER_HOME)|g; s|@HOST@|$(HOST)|g' \
	    -e '/^@REDIRECTS@$$/{r bin/redirects.conf' -e 'd}' \
	    "$$file" > "bin/$$(basename "$$file" .in)" || exit 1; \
	done
	@echo "Rendered Apache and systemd templates in bin/ for HOST=$(HOST)"

setup: venv
	@bin/website setup
	@$(MAKE) templates

check build update serve: venv
	@bin/website $@

clean:
	rm -rf $(VENV) bin/website bin/redirects.conf bin/website.conf bin/website-*.service bin/website-*.timer
