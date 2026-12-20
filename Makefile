UAT = docker compose -f compose.yml -f compose.edge.yml
DEV = docker compose -p capsah-dev -f compose.yml -f compose.dev.yml
.PHONY: dev dev-stop dev-logs up down logs test build
dev:
	$(DEV) up -d --build --wait
	@echo http://localhost:5186
dev-stop:
	$(DEV) down
dev-logs:
	$(DEV) logs -f
up:
	@docker network inspect yukiii-edge >/dev/null 2>&1 || docker network create yukiii-edge
	$(UAT) up -d --build --wait
	@echo http://localhost:8011
down:
	$(UAT) down
logs:
	$(UAT) logs -f
test:
	docker build --target test -t capsah-tests .
	sh scripts/test-db.sh
	npm --prefix frontend ci --ignore-scripts
	npm --prefix frontend test
build:
	npm --prefix frontend run build
