# PeerXchange Makefile

.PHONY: help setup clean test run-backend run-frontend docker-up docker-down

help:
	@echo "PeerXchange Development Commands"
	@echo "================================"
	@echo "setup          - Full project setup"
	@echo "setup-db       - Setup database only"
	@echo "clean          - Clean temporary files"
	@echo "test           - Run all tests"
	@echo "run-backend    - Start backend server"
	@echo "run-frontend   - Start frontend server"
	@echo "docker-up      - Start Docker services"
	@echo "docker-down    - Stop Docker services"
	@echo "install-backend - Install Python dependencies"
	@echo "install-frontend - Install Node.js dependencies"
	@echo "dev            - Start full development environment"

setup:
	python setup_database.py --full-setup
	python setup_database.py --setup-db

setup-db:
	python setup_database.py --setup-db

clean:
	@echo "Cleaning temporary files..."
	@if exist __pycache__ rmdir /s /q __pycache__
	@for /r %%i in (*.pyc) do @del "%%i" 2>nul
	@if exist logs rmdir /s /q logs
	@if exist temp rmdir /s /q temp
	@mkdir logs 2>nul
	@mkdir temp 2>nul
	@echo "Cleanup completed!"

test:
	pytest tests/ -v
	cd frontend && npm test

run-backend:
	python -m backend.main

run-frontend:
	cd frontend && npm start

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

install-backend:
	pip install -r requirements.txt

install-frontend:
	cd frontend && npm install

dev: docker-up
	@echo "Starting development environment..."
	@echo "Backend will be available at http://localhost:8000"
	@echo "Frontend will be available at http://localhost:3000"
	@echo "IPFS will be available at http://localhost:5001"
	@echo ""
	@echo "Run 'make run-backend' in another terminal to start the backend"
	@echo "Run 'make run-frontend' in another terminal to start the frontend"

status:
	@echo "Checking service status..."
	@docker ps --filter "name=peerxchange" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

logs:
	@echo "Docker container logs:"
	docker-compose logs -f

stop-all:
	docker-compose down
	@echo "All services stopped"

restart:
	docker-compose down
	docker-compose up -d
	@echo "Services restarted"