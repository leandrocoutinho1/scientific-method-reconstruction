PYTHON_BIN ?= python3.12
PYTHON ?= .venv/bin/python
GROBID_IMAGE ?= grobid/grobid:0.9.0-crf
GROBID_PORT ?= 8070

.PHONY: help setup lint format test check grobid-up grobid-down prepare pilot run metrics judge-discard analyze all

help:
	@echo "make setup        cria .venv e instala o projeto"
	@echo "make lint         verifica estilo e formatação (ruff)"
	@echo "make format       formata o código (ruff)"
	@echo "make test         roda os testes"
	@echo "make check        lint + test (o mesmo que o CI roda)"
	@echo "make grobid-up    sobe o GROBID ($(GROBID_IMAGE)) via Docker"
	@echo "make grobid-down  para o GROBID"
	@echo "make prepare      extrai artigos, sorteia lacunas e monta os contextos"
	@echo "make pilot        roda o piloto (o maior caso x 9 combinações)"
	@echo "                  retomar uma execução: make pilot RESUME=runs/<pasta>"
	@echo "make run          roda a rodada final: reconstrução, juiz e métricas"
	@echo "make metrics RUN=runs/<pasta>  recalcula as métricas de uma execução"
	@echo "make judge-discard RUN=runs/<pasta> REASON=\"...\""
	@echo "                  arquiva as avaliações do juiz para refazê-las com outro juiz"
	@echo "make analyze      gera tabelas e gráficos em analysis/ (RUN=runs/<pasta>; padrão: a mais recente)"
	@echo "make all          prepare + run + analyze"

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

grobid-up:
	docker run -d --rm --init --ulimit core=0 --name smr-grobid -p $(GROBID_PORT):8070 $(GROBID_IMAGE)
	@echo "GROBID subindo em http://localhost:$(GROBID_PORT) (aguarde ~1 min antes do make prepare)"

grobid-down:
	docker stop smr-grobid

prepare:
	$(PYTHON) -m smr prepare

pilot:
	$(PYTHON) -m smr pilot $(if $(RESUME),--resume $(RESUME))

run:
	$(PYTHON) -m smr run $(if $(RESUME),--resume $(RESUME))

metrics:
	$(PYTHON) -m smr metrics --run "$(RUN)"

judge-discard:
	$(PYTHON) -m smr judge-discard --run "$(RUN)" --reason "$(REASON)"

analyze:
	$(PYTHON) -m smr analyze $(if $(RUN),--run "$(RUN)")

all: prepare run analyze
