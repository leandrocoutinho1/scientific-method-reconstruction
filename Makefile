PYTHON_BIN ?= python3.12
PYTHON ?= .venv/bin/python

.PHONY: help setup lint format test check verify-data prepare pilot run analyze all

help:
	@echo "make setup        cria .venv e instala o projeto"
	@echo "make lint         verifica estilo e formatação (ruff)"
	@echo "make format       formata o código (ruff)"
	@echo "make test         roda os testes"
	@echo "make check        lint + test (o mesmo que o CI roda)"
	@echo "make verify-data  confere os PDFs em data/raw contra data/manifest.csv"
	@echo "make prepare      extrai artigos, sorteia lacunas e monta os contextos"
	@echo "make pilot        roda o piloto (1 caso x 9 combinações)"
	@echo "make run          roda a rodada final (reconstrução, juiz, métricas)"
	@echo "make analyze      gera tabelas e gráficos em analysis/"
	@echo "make all          verify-data + prepare + run + analyze"

setup:
	$(PYTHON_BIN) -m venv .venv
	$(PYTHON) -m pip install --upgrade pip
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

format:
	$(PYTHON) -m ruff check --fix .
	$(PYTHON) -m ruff format .

test:
	$(PYTHON) -m pytest

check: lint test

verify-data:
	$(PYTHON) -m smr verify-data

prepare:
	$(PYTHON) -m smr prepare

pilot:
	$(PYTHON) -m smr pilot

run:
	$(PYTHON) -m smr run

analyze:
	$(PYTHON) -m smr analyze

all: verify-data prepare run analyze
