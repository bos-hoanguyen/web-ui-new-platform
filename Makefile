SHELL := /bin/bash
VENV := .venv
PYTHON := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
PYTEST := $(VENV)/bin/pytest
NODE_VERSION := v22.15.1
NODE_DIST := node-$(NODE_VERSION)-linux-x64
NODE_ROOT := $(CURDIR)/.tools/node
NODE_BIN := $(NODE_ROOT)/bin
COREPACK := $(NODE_BIN)/corepack
PNPM := PATH="$(NODE_BIN):$$PATH" $(COREPACK) pnpm
FRONTEND_FILTER := @web-ui-new-platform/frontend

.PHONY: bootstrap build test validate loop stable-check autonomous

bootstrap:
	test -x $(NODE_BIN)/node || (mkdir -p .tools && curl -fsSL https://nodejs.org/dist/$(NODE_VERSION)/$(NODE_DIST).tar.xz -o /tmp/$(NODE_DIST).tar.xz && tar -xJf /tmp/$(NODE_DIST).tar.xz -C .tools && rm -rf $(NODE_ROOT) && mv .tools/$(NODE_DIST) $(NODE_ROOT))
	test -d $(VENV) || python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r apps/backend/requirements.txt -r apps/backend/requirements-dev.txt
	$(PNPM) install

build: bootstrap
	$(PYTHON) -m compileall apps/backend/app
	$(PNPM) --filter $(FRONTEND_FILTER) build

test: bootstrap
	PYTHONPATH=apps/backend $(PYTEST) apps/backend/tests
	$(PNPM) --filter $(FRONTEND_FILTER) test

validate: build
	PYTHONPATH=apps/backend $(PYTEST) apps/backend/tests/test_contract.py
	$(PNPM) --filter $(FRONTEND_FILTER) validate

loop:
	$(PYTHON) orchestration/loop/main_graph.py

stable-check: validate
	@echo "Platform validation completed successfully"

autonomous: build test validate
