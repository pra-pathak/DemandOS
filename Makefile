PY=uv run --frozen --no-dev python
.PHONY: setup migrate seed-demo dev test eval-forecast eval-policy eval-sequence
setup:
	uv sync --locked
	npm ci
	$(MAKE) migrate
migrate:
	$(PY) -c "from app.store import init; init()"
seed-demo:
	$(PY) -m app.report seed
dev:
	$(PY) -m uvicorn app.main:app --port 8061 --no-access-log
test:
	$(PY) -m pytest -q
eval-forecast eval-policy:
	$(PY) -m app.report
eval-sequence:
	$(PY) -m app.sequence
