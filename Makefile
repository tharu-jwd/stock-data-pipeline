.PHONY: help build up down restart logs shell test clean format lint

help:
	@echo "Stock Data Pipeline - Make Commands"
	@echo ""
	@echo "Available commands:"
	@echo "  make build      - Build Docker containers"
	@echo "  make up         - Start all services"
	@echo "  make down       - Stop all services"
	@echo "  make restart    - Restart all services"
	@echo "  make logs       - View logs from all services"
	@echo "  make shell      - Open shell in app container"
	@echo "  make run        - Run the pipeline with default settings"
	@echo "  make test       - Run tests"
	@echo "  make format     - Format code with black"
	@echo "  make lint       - Run linters (flake8)"
	@echo "  make clean      - Remove containers and volumes"
	@echo "  make jupyter    - Open Jupyter notebook"

build:
	docker-compose build

up:
	docker-compose up -d
	@echo "Services started! Access Jupyter at http://localhost:8888"

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

shell:
	docker-compose exec app bash

run:
	docker-compose exec app python -m src.main

test:
	docker-compose exec app pytest -v

format:
	docker-compose exec app black src/

lint:
	docker-compose exec app flake8 src/

clean:
	docker-compose down -v
	@echo "Containers and volumes removed"

jupyter:
	@echo "Jupyter notebook is available at http://localhost:8888"
	@open http://localhost:8888 || xdg-open http://localhost:8888 || echo "Open http://localhost:8888 in your browser"

# Database commands
db-shell:
	docker-compose exec postgres psql -U fintech -d stock_data

db-backup:
	docker-compose exec postgres pg_dump -U fintech stock_data > backup_$$(date +%Y%m%d_%H%M%S).sql

# Development commands
dev-setup: build up
	@echo "Development environment ready!"
	@echo "Run 'make run' to execute the pipeline"
	@echo "Run 'make jupyter' to open Jupyter notebook"
