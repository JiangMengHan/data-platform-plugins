.PHONY: check sync

sync:
	python3 scripts/sync-data-platform-plugins.py

check:
	@task_dir="$${TASK_DIR:-$$(./scripts/new-task.sh plugin-check)}"; \
	  mkdir -p "$$task_dir/work" && \
	  TASK_DIR="$$task_dir" TMPDIR="$$task_dir/work" TMP="$$task_dir/work" TEMP="$$task_dir/work" PYTHONDONTWRITEBYTECODE=1 python3 scripts/verify-data-platform-plugin.py && \
	  TASK_DIR="$$task_dir" TMPDIR="$$task_dir/work" TMP="$$task_dir/work" TEMP="$$task_dir/work" PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts -p 'test_*.py' && \
	  TASK_DIR="$$task_dir" TMPDIR="$$task_dir/work" TMP="$$task_dir/work" TEMP="$$task_dir/work" pnpm test
