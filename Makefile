KUBE_CONTEXT ?= kubernetes-admin@cluster.local
KUBECTL := kubectl --context $(KUBE_CONTEXT)
SECRETS_DIR ?= $(HOME)/workspace/secrets/viewmaster
PROD_ENV ?= $(SECRETS_DIR)/prod.env

.PHONY: secrets

secrets: ## Create/update the Secret in the cluster from PROD_ENV
	@KUBECTL="$(KUBECTL)" scripts/create-secrets "$(PROD_ENV)"
