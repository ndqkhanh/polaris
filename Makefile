# Polaris — make targets.
# `make ci` mirrors CI (lint + typecheck + tests + docs build).

PACKAGES := packages/polaris-core \
            packages/polaris-cli \
            packages/polaris-daemon \
            packages/polaris-domains \
            packages/polaris-skills \
            packages/polaris-evals \
            packages/polaris-mcp \
            packages/polaris-ops

PYTHON ?= python3

.PHONY: help install install-dev lint typecheck test test-fast \
        docs docs-serve clean ci

help:
	@echo "Polaris — make targets:"
	@echo "  install        Editable install of all packages."
	@echo "  install-dev    Editable install + dev extras (ruff, pyright, pytest, mkdocs)."
	@echo "  lint           ruff check on all packages."
	@echo "  typecheck      pyright on polaris-core + polaris-cli (skipped if pyright missing)."
	@echo "  test           Full pytest suite across all packages."
	@echo "  test-fast      Stops on first failure (-x)."
	@echo "  docs           Build the docs site in --strict mode."
	@echo "  docs-serve     Live-serve the docs site at http://127.0.0.1:8000."
	@echo "  ci             lint + typecheck + test + docs (CI mirror)."
	@echo "  clean          Remove pytest/coverage/mkdocs artefacts."

install:
	$(PYTHON) -m pip install $(addprefix -e ,$(PACKAGES))

install-dev:
	$(PYTHON) -m pip install ruff pyright pytest pytest-cov
	$(PYTHON) -m pip install -r requirements-docs.txt
	$(PYTHON) -m pip install $(addprefix -e ,$(PACKAGES))

lint:
	$(PYTHON) -m ruff check $(PACKAGES)

typecheck:
	@if command -v pyright >/dev/null 2>&1 || $(PYTHON) -c "import pyright" 2>/dev/null; then \
		$(PYTHON) -m pyright \
			packages/polaris-core/src \
			packages/polaris-cli/src; \
	else \
		echo "(pyright not installed; skipping — install via 'make install-dev')"; \
	fi

test:
	$(PYTHON) -m pytest packages -q

test-fast:
	$(PYTHON) -m pytest packages -q -x

docs:
	$(PYTHON) -m mkdocs build --strict

docs-serve:
	$(PYTHON) -m mkdocs serve

clean:
	rm -rf .pytest_cache .coverage htmlcov site
	find . -type d \( -name __pycache__ -o -name "*.egg-info" \) -prune -exec rm -rf {} +

ci: lint typecheck test docs
	@echo "Polaris CI ok"
