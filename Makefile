.PHONY: test eval eval-dev tune eval-st

test:
	python -m pytest -q

eval:
	python -m kbrag eval --split test --out reports/latest

eval-dev:
	python -m kbrag eval --split dev --out reports/latest-dev

tune:
	python -m kbrag tune --save

# Needs `pip install sentence-transformers` and downloads two small models.
eval-st:
	python -m kbrag eval --split test --out reports/latest-st \
	  --pipelines "bm25,dense:st:sentence-transformers/all-MiniLM-L6-v2,hybrid:st:sentence-transformers/all-MiniLM-L6-v2,hybrid:st:sentence-transformers/all-MiniLM-L6-v2>ce:cross-encoder/ms-marco-MiniLM-L-6-v2"
