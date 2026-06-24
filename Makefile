# ──────────────────────────────────────────────────────────────────────────
# Tremor (BLAST RADIUS) — one-command demo.
#   make install   install backend (+ frontend if node present)
#   make demo      boot backend + frontend, seed graph, open dashboard
#   make backend   run FastAPI only (offline path, zero credentials)
#   make web       run Next.js dashboard only
#   make test      run the test suite
# Everything runs offline via ORBIT_TRANSPORT=local. No cloud creds required.
# ──────────────────────────────────────────────────────────────────────────
PY ?= python
PIP ?= $(PY) -m pip
PORT ?= 8000

.PHONY: install backend web demo test lint seed clean help orbit-check

help:
	@echo "make install | make demo | make backend | make web | make test"

install:
	$(PIP) install -r requirements.txt
	@if command -v npm >/dev/null 2>&1; then \
		echo "==> installing web deps"; cd web && npm install; \
	else echo "==> npm not found; skipping web (backend still runs)"; fi
	@test -f .env || cp .env.example .env
	@echo "==> install complete. Run 'make demo'."

backend:
	@test -f .env || cp .env.example .env
	$(PY) -m uvicorn server.main:app --host 0.0.0.0 --port $(PORT) --reload

web:
	cd web && npm run dev

seed:
	$(PY) -m agents.orchestrator --seed

# Boot backend (background) + frontend (foreground). Ctrl-C stops both.
demo:
	@test -f .env || cp .env.example .env
	@echo "==> Tremor demo: backend :$(PORT) + dashboard :3000"
	@( $(PY) -m uvicorn server.main:app --host 0.0.0.0 --port $(PORT) & echo $$! > .demo.pid ) ; \
	if command -v npm >/dev/null 2>&1; then cd web && npm run dev ; \
	else echo "npm missing — backend only. API at http://localhost:$(PORT)/health"; wait ; fi ; \
	kill `cat .demo.pid` 2>/dev/null || true ; rm -f .demo.pid

# Prove the Orbit integration end to end (set ORBIT_TRANSPORT or pass T=…)
orbit-check:
	$(PY) scripts/verify_orbit.py $(if $(T),--transport $(T),)

test:
	$(PY) -m pytest

lint:
	$(PY) -m ruff check . || true

clean:
	rm -f .demo.pid *.duckdb
	rm -rf .orbit .pytest_cache
