# ============================================
# ROI Simulator MVP - Makefile
# ============================================

.PHONY: help build up down logs shell test clean

# Default target
help:
	@echo "ROI Simulator MVP - Docker Commands"
	@echo "===================================="
	@echo "make build    - Build Docker image"
	@echo "make up       - Start containers"
	@echo "make down     - Stop containers"
	@echo "make logs     - View logs"
	@echo "make shell    - Open shell in container"
	@echo "make test     - Run tests in container"
	@echo "make clean    - Remove containers and images"
	@echo "make restart  - Restart containers"

# Build the Docker image
build:
	docker compose build

# Start containers in detached mode
up:
	docker compose up -d

# Start containers with logs
up-logs:
	docker compose up

# Stop containers
down:
	docker compose down

# View logs
logs:
	docker compose logs -f roi-api

# Open shell in running container
shell:
	docker compose exec roi-api /bin/bash

# Run tests
test:
	docker compose exec roi-api pytest -v

# Clean up everything
clean:
	docker compose down -v --rmi local
	docker system prune -f

# Restart containers
restart: down up

# Build and start
start: build up
	@echo "API running at http://localhost:8000"
	@echo "Docs at http://localhost:8000/docs"

# Check health
health:
	@curl -s http://localhost:8000/api/v1/health | python -m json.tool