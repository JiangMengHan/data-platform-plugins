.PHONY: check sync

sync:
	python3 scripts/sync-data-platform-plugins.py

check:
	@set -e; export TASK_DIR="$${TASK_DIR:-$$(./scripts/new-task.sh plugin-check)}"; \
	  mkdir -p "$$TASK_DIR/work"; \
	  export TMPDIR="$$TASK_DIR/work" TMP="$$TASK_DIR/work" TEMP="$$TASK_DIR/work" GOTMPDIR="$$TASK_DIR/work" PYTHONDONTWRITEBYTECODE=1; \
	  go test ./cmd/data-platform-hook; \
	  python3 scripts/verify-data-platform-plugin.py; \
	  python3 -m unittest discover -s scripts -p 'test_*.py'; \
	  pnpm test
