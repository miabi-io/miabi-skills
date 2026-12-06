PYTHON ?= python3
SCHEMA ?= https://docs.miabi.io/schema/miabi.io-v1.schema.json
RUNS ?= 3
CASE ?=

.PHONY: validate evals eval-smoke

validate:
	$(PYTHON) scripts/validate.py --schema $(SCHEMA)

evals:
	claude plugin eval . --trust-plugin --no-publish --runs $(RUNS) -j 4 --threshold 0.8 $(if $(CASE),--case $(CASE))

eval-smoke:
	claude plugin eval . --trust-plugin --no-publish --runs 1 --ablation none -j 4 --max-cost-usd 5 $(if $(CASE),--case $(CASE))
