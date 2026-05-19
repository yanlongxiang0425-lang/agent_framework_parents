PYTHON ?= python3
PYTHONPATH ?= .

.PHONY: compile test validate-real

compile:
	PYTHONPATH="$(PYTHONPATH)" $(PYTHON) -m compileall -q agent_framework/business/material_classification agent_framework/agent_cli.py

test:
	PYTHONPATH="$(PYTHONPATH)" $(PYTHON) -m unittest agent_framework.tests.test_material_classification_agent -v

validate-real:
	PYTHONPATH="$(PYTHONPATH)" $(PYTHON) scripts/validate_real_sample.py
