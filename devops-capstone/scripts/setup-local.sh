#!/usr/bin/env bash
# One-shot local setup: cluster + monitoring (Terraform) -> image -> manifests.
set -euo pipefail
cd "$(dirname "$0")/.."

(cd terraform && terraform init && terraform apply -auto-approve)
export KUBECONFIG="$(cd terraform && terraform output -raw kubeconfig_path)"

docker build -t ghcr.io/durgeshkr302/devops-capstone:latest ./app
kind load docker-image ghcr.io/durgeshkr302/devops-capstone:latest --name devops-capstone

kubectl apply -f k8s/
kubectl apply -f k8s/monitoring/
kubectl -n devops-capstone rollout status deployment/taskapp-blue --timeout=120s
echo "Add to /etc/hosts:  127.0.0.1 taskapp.local   then open http://taskapp.local:8080"
