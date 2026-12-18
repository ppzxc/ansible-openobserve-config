.PHONY: test test-fast
test:
	uv run pytest -n 4 --dist loadgroup -q
test-fast:
	bash scripts/run-fast-tests.sh
