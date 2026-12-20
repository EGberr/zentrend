.PHONY: help install api web dev build app collect test lint eval

help:               ## Show this list
	@grep -E '^[a-z]+:.*##' $(MAKEFILE_LIST) | sed -E 's/:.*## /\t/'

install:            ## Install backend (uv) and frontend (pnpm) dependencies
	cd backend && uv sync
	cd web && pnpm install

api:                ## Run the API on :8477 (it also serves web/dist when built)
	cd backend && uv run uvicorn app.main:app --reload --port 8477

web:                ## Run the Vite dev server on :5177
	cd web && pnpm dev

dev:                ## Run both
	$(MAKE) -j2 api web

build:              ## Build the frontend
	cd web && pnpm build

app:                ## Build Zentrend.app and install it in ~/Applications (macOS)
	./mac/build.sh

collect:            ## Collect every source that is due, then rebuild the analysis
	cd backend && uv run python -m app.jobs

test:               ## Backend and frontend tests
	cd backend && uv run pytest -q
	cd web && pnpm check && pnpm test

lint:               ## Lint and formatting
	cd backend && uv run ruff check . && uv run ruff format --check .

eval:               ## Compare the four retrieval modes on your own database
	cd backend && uv run python -m eval.retrieval
