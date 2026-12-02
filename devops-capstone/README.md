# DevOps Capstone - End-to-End Automation Platform

**Author:** Durgesh Kumar

A complete, reproducible DevOps platform for a sample **Task Tracker API** (Python/Flask).
Every `git push` to `main` is tested, scanned, containerised, published and released to
Kubernetes with a **blue-green deployment strategy**, while Prometheus, Grafana and Loki
provide observability.

## Architecture

```mermaid
flowchart LR
  Dev[Developer] -->|git push| GH[GitHub repo]
  GH --> CI[GitHub Actions]
  subgraph Pipeline
    CI --> T[flake8 + bandit + pytest]
    T --> B[Docker build]
    B --> S[Trivy scan]
    S --> R[(GHCR registry)]
    R --> D[Blue-green deploy script]
  end
  D --> K8s
  subgraph K8s[Kubernetes - kind cluster provisioned by Terraform]
    ING[Ingress NGINX] --> SVC[Service taskapp]
    SVC -->|slot=blue| BL[Deployment blue]
    SVC -.->|slot=green| GR[Deployment green]
    BL --> HPA[HPA 2-6 pods]
  end
  K8s --> PR[Prometheus]
  K8s --> LK[Loki/Promtail]
  PR --> GF[Grafana + Alertmanager]
  LK --> GF
```

## Requirement coverage

| Requirement | Implementation |
|---|---|
| Version control | Git + GitHub, regular commits, PR-triggered CI |
| CI/CD pipeline | `.github/workflows/ci-cd.yml` (lint, SAST, tests, build, scan, push, deploy) |
| Containerization | `app/Dockerfile` - multi-stage, non-root, healthcheck; `docker-compose.yml` |
| Kubernetes orchestration | `k8s/` - namespace, config/secret, deployments, services, ingress, HPA, PDB, NetworkPolicy |
| Infrastructure automation | `terraform/` - kind cluster, ingress-nginx, kube-prometheus-stack, Loki (IaC) |
| Monitoring | Prometheus metrics (`/metrics`), alert rules, Grafana dashboard |
| Logging | Structured JSON logs -> Promtail -> Loki -> Grafana |
| Security | Bandit (SAST), Trivy (image scan), non-root + read-only FS, dropped capabilities, NetworkPolicy, secrets not committed |
| Advanced deployment | Blue-green with smoke test, automatic abort and one-command rollback |
| Recoverability | Probes self-heal pods, PDB, HPA, `scripts/rollback.sh` |

## Repository layout

```
app/                 Flask app, tests, Dockerfile
.github/workflows/   CI/CD pipeline
k8s/                 Kubernetes manifests (+ monitoring/ CRDs)
terraform/           Infrastructure as code
monitoring/          Prometheus, alert rules, Promtail, Grafana provisioning (docker-compose)
scripts/             setup-local.sh, deploy-bluegreen.sh, rollback.sh
logs/                Sample application logs / pipeline output
docs/screenshots/    Evidence screenshots
```

## Prerequisites
Docker, Python 3.12, `kubectl`, `kind`, `terraform >= 1.5`, `helm` (optional).

## How to run

### A) Quick local run (Docker Compose)
```bash
make up                 # app + Prometheus + Grafana + Loki
curl localhost:8000/health
curl -X POST localhost:8000/api/tasks -H 'Content-Type: application/json' -d '{"title":"demo"}'
```
- App: http://localhost:8000
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (admin / `$GRAFANA_PASSWORD`, default `admin`) -> dashboard **Task App Overview**

### B) Full platform on Kubernetes
```bash
make tf-up              # Terraform: kind cluster + ingress + monitoring + loki, then deploys app
echo "127.0.0.1 taskapp.local" | sudo tee -a /etc/hosts
curl http://taskapp.local:8080/            # shows version + slot (blue)
```

### C) Blue-green release and rollback
```bash
make deploy             # deploys to idle colour, smoke-tests, switches Service, scales old to 0
curl http://taskapp.local:8080/            # slot now shows green
make rollback           # instant switch back
```

### D) Tests
```bash
make install && make lint && make test
```

## CI/CD setup on GitHub
1. Push the repo to GitHub - the `test` and `build` jobs run automatically; image is pushed to GHCR.
2. For automatic deploy: Settings -> Secrets -> add `KUBE_CONFIG` (base64 of kubeconfig of a reachable cluster) and Settings -> Variables -> `DEPLOY_ENABLED=true`.

## Observability
- Metrics: `http_requests_total`, `http_request_duration_seconds`
- Alerts: AppDown, HighErrorRate (>5%), HighLatencyP95 (>500ms)
- Logs: JSON with `request_id`, `status`, `duration_ms`, `slot`, `version` (see `logs/sample-app.log`)

## Cleanup
```bash
make down      # compose
make tf-down   # cluster
```

## Conclusion
The platform automates the full lifecycle from commit to production with built-in
testing, security scanning, observability and a safe, reversible release strategy.
