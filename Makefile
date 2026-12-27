PYTHON ?= python3

.PHONY: demo workspace check check-postgres check-memory preview preview-evidence preview-experiment
check:
	$(PYTHON) -B -m unittest discover -s tests -v

check-memory:
	$(PYTHON) -B -m tests.memory_eval

check-postgres:
	$(PYTHON) -B -m unittest -v tests.postgres_workspace tests.postgres_evidence tests.postgres_experiments

preview:
	$(PYTHON) -B -m assurance_lab

preview-evidence:
	$(PYTHON) -B -m assurance_lab --evidence

preview-experiment:
	$(PYTHON) -B -m assurance_lab --experiment

workspace:
	npm --prefix web run build
	$(PYTHON) -B -m assurance_lab --workspace

demo:
	npm --prefix web run build
	$(PYTHON) -B -m assurance_lab --demo
