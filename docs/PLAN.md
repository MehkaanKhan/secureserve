# SecureServe: Project Plan

**Title:** SecureServe: A DevSecOps and GitOps Pipeline for a Self-Hosted LLM Service
**Course:** CSC-341 DevOps and Cloud Computing Foundations, Fall 2026 (Muhammad Ali)
**Category:** G (AI Service Operations) + E (Monitoring) | **Planned tier:** Excellence
**Demo slot:** Wk-16 (5 Jan)

## Problem (for the proposal)
AI services are being shipped fast, often with leaked keys, vulnerable images and no
safe way to roll back. SecureServe deploys a small RAG assistant (answers questions
about university documents) through a pipeline that blocks insecure code and images
before deployment, deploys through GitOps, and monitors the running model.

## Tools
Git/GitHub, Docker, Docker Compose, Kubernetes (kind), GitHub Actions, GHCR, ArgoCD,
Gitleaks, Semgrep, Trivy, Syft (SBOM), Prometheus, Grafana, Loki, k6, Terraform,
FastAPI, Ollama (qwen2.5:0.5b), ChromaDB.

## Roles (each member owns one area and commits it from their own account)
| Member | Role | Owns |
|---|---|---|
| A | App and AI | `app/`: FastAPI, RAG, `LLM_BACKEND=mock/ollama`, `/health`, `/metrics`, pytest |
| B | Containers and Kubernetes | `docker/`, `k8s/`: Dockerfiles, Compose, Deployment, Service, Ingress, ConfigMap, Secret, HPA |
| C | CI/CD, GitOps and IaC | `.github/workflows/`, `gitops/`, `terraform/`: CI, GHCR push, ArgoCD, image tag bump, Terraform |
| D | Security and Observability | `security/`, `monitoring/`, `loadtest/`: Gitleaks, Semgrep, Trivy, SBOM, Prometheus, Grafana, Loki, alerts, k6 |

The leader also does Step 0 (repo setup). Everyone writes their own section of the report.

## Timeline
| Phase | Dates | Goal | Tasks |
|---|---|---|---|
| 0. Setup | 19 Dec | Repo ready | Leader runs `scripts/leader-setup.sh` |
| 1. Foundation | 19 to 24 Dec | Commit to running app via Compose | A: API in mock mode + tests. B: Dockerfiles + Compose. C: CI (lint, test, build, push). D: Prometheus + Grafana in Compose |
| 2. Security + K8s | 25 to 29 Dec | Advanced tier | A: RAG + ChromaDB. B: K8s manifests on kind. C: ArgoCD + tag bump. D: Gitleaks, Semgrep, Trivy, SBOM gates |
| 3. Excellence | 30 Dec to 2 Jan | Full feature set | A: real Ollama + LLM metrics. B: HPA + resource limits. C: Terraform VM + GitOps rollback. D: alerts, Loki, k6 |
| 4. Freeze | 3 to 5 Jan | No new features | README, architecture diagram, report (2 to 4 pages), demo rehearsal, viva prep |

**Fallback rule:** if anything is unstable by 2 Jan, demo with `LLM_BACKEND=mock`. The pipeline is the project.

## Demo script
1. Commit a fake API key: Gitleaks blocks the PR.
2. Use a vulnerable base image: Trivy fails the build.
3. Fix both and merge: CI passes, ArgoCD syncs, the app answers a question.
4. Run k6: HPA scales pods, Grafana shows latency and tokens/sec.
5. `git revert` the release: ArgoCD rolls back, the alert clears.

## Requirement checklist
- [ ] GitHub with branches and PRs, every member has commits
- [ ] App runs from Dockerfiles
- [ ] Docker Compose and Kubernetes
- [ ] GitHub Actions on push/PR: build, test, deploy
- [ ] Monitoring: metrics and centralized logs
- [ ] Terraform + cloud (optional credit)
- [ ] Dashboards and alerts
- [ ] Automated tests in pipeline
- [ ] Documented rollback
- [ ] README, architecture diagram, report, AI use disclosed
- [ ] Cloud resources destroyed after demo
