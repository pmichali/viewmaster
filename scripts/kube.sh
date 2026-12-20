# Sourced by the cluster scripts, so that they all use the same cluster, whatever
# kubectl's current context is.
NAMESPACE=viewmaster
KUBE_CONTEXT="${KUBE_CONTEXT:-kubernetes-admin@cluster.local}"
KUBECTL=(kubectl --context "$KUBE_CONTEXT")

APP_DEPLOYMENT=deployment/viewmaster
APP_SELECTOR=app=viewmaster,tier=app
DB_DEPLOYMENT=deployment/postgres
DB_SELECTOR=app=viewmaster,tier=postgres
