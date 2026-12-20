SHELL := /bin/bash

# Container image (see the Dockerfile). The cluster's nodes are arm64.
DOCKER_USER ?= pmichali
IMAGE_NAME ?= viewmaster-app
IMAGE_PLATFORM ?= linux/arm64

# Cluster. Every command names the context, so that it cannot act on another cluster.
KUBE_CONTEXT ?= kubernetes-admin@cluster.local
NAMESPACE := viewmaster
KUBECTL := kubectl --context $(KUBE_CONTEXT)
export KUBE_CONTEXT

# PostgreSQL for dev, dev-copy and test-postgres. Keep it the same as in deploy/postgres.yaml.
POSTGRES_IMAGE ?= postgres:16.16-alpine

# uv for "make audit": older releases do not audit. Keep it the same as in the Dockerfile.
AUDIT_UV_VERSION := 0.13.15

# Folders outside of the project, named by environment variables (set them in your shell profile; see
# DEVELOPMENT.md). There is no default: a command that needs one stops if it is not set.
# VIEWMASTER_SECRETS_DIR has prod.env and dev.env. Or set SECRETS_DIR.
SECRETS_DIR ?= $(VIEWMASTER_SECRETS_DIR)
PROD_ENV = $(SECRETS_DIR)/prod.env
DEV_ENV = $(SECRETS_DIR)/dev.env
need_secrets = @test -n "$(SECRETS_DIR)" || { echo "VIEWMASTER_SECRETS_DIR is not set: the folder with prod.env and dev.env (see DEVELOPMENT.md)." >&2; exit 1; }
# VIEWMASTER_BACKUP_DIR is for database dumps. The scripts get it as BACKUP_DIR, and check it.
BACKUPS = BACKUP_DIR="$(VIEWMASTER_BACKUP_DIR)"

.DEFAULT_GOAL := help
.PHONY: help sync check fix format audit type-check test test-postgres coverage set-version tag build-local build secrets diff deploy dev dev-copy db-backup db-restore clean

help: ## Show this help
	@echo "Usage: make [target]"
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{ printf "  %-14s %s\n", $$1, $$2 }'

sync: ## Install/update dependencies using uv
	uv sync

check: ## Run the Ruff linter, and check the formatting [ARGS=...]
	uv run ruff check $(ARGS) .
	uv run ruff format --check .

fix: ## Fix what Ruff can fix automatically
	uv run ruff check --fix $(ARGS) .

format: ## Reformat files with Ruff
	uv run ruff format $(ARGS) .

audit: ## Check the locked packages for known vulnerabilities (asks OSV; needs the network)
	uvx uv@$(AUDIT_UV_VERSION) audit --locked --preview-features audit

type-check: ## Run the ty type checker
	uv run ty check $(ARGS)

test: ## Run the tests (SQLite; no cluster, no Docker) [ARGS=...]
	uv run pytest $(ARGS)

test-postgres: ## Run the tests on a temporary PostgreSQL container (needs Docker) [ARGS=...]
	@POSTGRES_IMAGE=$(POSTGRES_IMAGE) scripts/test-postgres $(ARGS)

coverage: ## Run the tests with a coverage report (also in htmlcov/)
	uv run pytest --cov --cov-report=term-missing --cov-report=html

set-version: ## Set the version everywhere: VERSION=X.Y.Z
	@scripts/set-version "$(VERSION)"

tag: ## Tag the release (clean tree, versions agree): MSG="..."
	@test -n "$(MSG)" || { echo 'Usage: make tag MSG="release notes"'; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "The working tree is not clean. Commit first."; exit 1; }
	@version=$$(scripts/set-version --check) || exit 1; \
	git tag -a "V$$version" -m "$(MSG)" && echo "Created tag V$$version (not pushed)."

build-local: ## Build the image for the current version, without pushing it
	@version=$$(scripts/set-version --check) || exit 1; \
	docker buildx build --platform $(IMAGE_PLATFORM) --load -t $(DOCKER_USER)/$(IMAGE_NAME):v$$version-local .

build: ## Build the image for the current version and push it to Docker Hub
	@version=$$(scripts/set-version --check) || exit 1; \
	docker buildx build --platform $(IMAGE_PLATFORM) --push -t $(DOCKER_USER)/$(IMAGE_NAME):v$$version .

secrets: ## Create/update the Secret in the cluster from PROD_ENV
	$(need_secrets)
	@KUBECTL="$(KUBECTL)" scripts/create-secrets "$(PROD_ENV)"

# kubectl diff exits with 1 when there are differences.
diff: ## Show what deploy would change in the cluster (changes nothing)
	@$(KUBECTL) diff -f deploy/deployment.yaml; status=$$?; [ $$status -le 1 ]

deploy: ## Back up the database, and deploy the current version (build it first) [SKIP_BACKUP=1]
	@version=$$(scripts/set-version --check) || exit 1; \
	image=$(DOCKER_USER)/$(IMAGE_NAME):v$$version; \
	docker manifest inspect $$image >/dev/null || { echo "Cannot find $$image in the registry. Run: make build"; exit 1; }
	@$(if $(SKIP_BACKUP),echo "Skipping the backup.",KUBECTL="$(KUBECTL)" $(BACKUPS) scripts/db-backup)
	$(KUBECTL) apply -f deploy/deployment.yaml
	$(KUBECTL) rollout status deployment/viewmaster -n $(NAMESPACE) --timeout=5m

dev: ## Run the app on a temporary, empty database (needs Docker) [DEV_PORT=8000]
	$(need_secrets)
	@POSTGRES_IMAGE=$(POSTGRES_IMAGE) DEV_ENV="$(DEV_ENV)" scripts/dev-copy --empty

dev-copy: ## Run the app on a temporary copy of a database backup: [BACKUP=file, default newest]
	$(need_secrets)
	@POSTGRES_IMAGE=$(POSTGRES_IMAGE) DEV_ENV="$(DEV_ENV)" $(BACKUPS) scripts/dev-copy "$(BACKUP)"

db-backup: ## Back up the cluster's database to VIEWMASTER_BACKUP_DIR; delete such backups older than 35 days
	@KUBECTL="$(KUBECTL)" $(BACKUPS) scripts/db-backup

db-restore: ## Replace the cluster's database with a backup: BACKUP=file [START=0]
	@KUBECTL="$(KUBECTL)" START="$(START)" $(BACKUPS) scripts/db-restore "$(BACKUP)"

clean: ## Remove the virtualenv and Python caches
	rm -rf .venv
	find . -type d -name "__pycache__" -exec rm -rf {} +
