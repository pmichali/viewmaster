SHELL := /bin/bash

# Container image (see the Dockerfile). The cluster's nodes are arm64.
DOCKER_USER ?= pmichali
IMAGE_NAME ?= viewmaster-app
IMAGE_PLATFORM ?= linux/arm64

# Cluster. Every command names the context, so that it cannot act on another cluster.
KUBE_CONTEXT ?= kubernetes-admin@cluster.local
NAMESPACE := viewmaster
KUBECTL := kubectl --context $(KUBE_CONTEXT)

SECRETS_DIR ?= $(HOME)/workspace/secrets/viewmaster
PROD_ENV ?= $(SECRETS_DIR)/prod.env

CODE := movie_library/viewmaster

.DEFAULT_GOAL := help
.PHONY: help sync check format set-version tag build-local build secrets diff deploy clean

help: ## Show this help
	@echo "Usage: make [target]"
	@grep -E '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F ':.*## ' '{ printf "  %-14s %s\n", $$1, $$2 }'

sync: ## Install/update dependencies using uv
	uv sync

check: ## Run pylint, and check the formatting with black
	cd movie_library && uv run pylint viewmaster --ignore migrations --disable=no-member
	uv run black --check $(CODE)

format: ## Reformat files with black
	uv run black $(CODE)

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
	@KUBECTL="$(KUBECTL)" scripts/create-secrets "$(PROD_ENV)"

# kubectl diff exits with 1 when there are differences.
diff: ## Show what deploy would change in the cluster (changes nothing)
	@$(KUBECTL) diff -f deploy/deployment.yaml; status=$$?; [ $$status -le 1 ]

deploy: ## Deploy the current version (build it, and back up the database, first)
	@version=$$(scripts/set-version --check) || exit 1; \
	image=$(DOCKER_USER)/$(IMAGE_NAME):v$$version; \
	docker manifest inspect $$image >/dev/null || { echo "Cannot find $$image in the registry. Run: make build"; exit 1; }
	$(KUBECTL) apply -f deploy/deployment.yaml
	$(KUBECTL) rollout status deployment/viewmaster -n $(NAMESPACE) --timeout=5m

clean: ## Remove the virtualenv and Python caches
	rm -rf .venv
	find . -type d -name "__pycache__" -exec rm -rf {} +
