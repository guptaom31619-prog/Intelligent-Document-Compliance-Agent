.PHONY: install install-backend install-frontend \
        dev dev-backend dev-frontend \
        test stop clean help

BACKEND_DIR  := backend
FRONTEND_DIR := frontend
VENV_BIN     := $(BACKEND_DIR)/.venv/bin

# ─── Install ──────────────────────────────────────────────────────────────────

install: install-backend install-frontend ## Install all dependencies

install-backend: ## Create venv and install Python dependencies (including test deps)
	python3 -m venv $(BACKEND_DIR)/.venv
	$(VENV_BIN)/pip install --upgrade pip
	$(VENV_BIN)/pip install -r $(BACKEND_DIR)/requirements-dev.txt

install-frontend: ## Install Node dependencies
	npm install --prefix $(FRONTEND_DIR)

# ─── Dev servers ──────────────────────────────────────────────────────────────

dev: ## Start backend and frontend concurrently
	@echo "Starting backend on http://localhost:8000 and frontend on http://localhost:5173"
	@$(MAKE) dev-backend & $(MAKE) dev-frontend

dev-backend: ## Start FastAPI with uvicorn (hot-reload)
	cd $(BACKEND_DIR) && .venv/bin/uvicorn app:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Start Vite dev server
	npm run dev --prefix $(FRONTEND_DIR)

# ─── Testing ──────────────────────────────────────────────────────────────────

test: test-backend test-frontend ## Run all tests

test-backend: ## Run backend pytest suite
	cd $(BACKEND_DIR) && .venv/bin/python -m pytest tests/ -v --tb=short

test-frontend: ## Type check and build frontend
	cd $(FRONTEND_DIR) && npx tsc --noEmit
	cd $(FRONTEND_DIR) && npm run build

# ─── Cleanup ──────────────────────────────────────────────────────────────────

stop: ## Kill processes on backend and frontend ports
	-lsof -ti :8000 | xargs kill -9 2>/dev/null || true
	-lsof -ti :5173 | xargs kill -9 2>/dev/null || true
	@echo "Stopped servers on :8000 and :5173"

clean: ## Remove venv, node_modules, uploads, dist, and caches
	rm -rf $(BACKEND_DIR)/.venv
	rm -rf $(FRONTEND_DIR)/node_modules
	rm -rf $(FRONTEND_DIR)/dist
	rm -rf $(BACKEND_DIR)/uploads
	rm -rf $(BACKEND_DIR)/tests/fixtures
	find $(BACKEND_DIR) -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	@echo "Clean complete"

# ─── Help ─────────────────────────────────────────────────────────────────────

help: ## Show available commands
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*##"}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'
