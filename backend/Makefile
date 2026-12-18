# Used by `sam build` (BuildMethod: makefile). Packages only what Lambda needs:
# the app, the generated data, and Linux arm64 wheels for the runtime deps.
build-ClassPulseApi:
	pip3 install --quiet --target "$(ARTIFACTS_DIR)" --platform manylinux2014_aarch64 \
		--implementation cp --python-version 3.11 --only-binary=:all: -r requirements.txt
	mkdir -p "$(ARTIFACTS_DIR)/data/generated"
	cp -R app "$(ARTIFACTS_DIR)/app"
	cp data/__init__.py data/scenarios.yaml "$(ARTIFACTS_DIR)/data/"
	cp data/generated/*.json "$(ARTIFACTS_DIR)/data/generated/"
	rm -rf "$(ARTIFACTS_DIR)/app/__pycache__"

# Local helpers
data:
	uv run python data/generate_data.py --all
test:
	uv run pytest -q
evals:
	uv run python evals/run_evals.py
dev:
	uv run uvicorn app.main:app --reload --port 8000
requirements:
	uv export --no-dev --no-hashes --no-emit-project -q > requirements.txt

.PHONY: data test evals dev requirements
