# SecureServe

A DevSecOps and GitOps pipeline for a self-hosted LLM service (CSC-341, Fall 2026).

A small RAG assistant answers questions about university documents. Every change goes
through security gates (Gitleaks, Semgrep, Trivy, SBOM) before ArgoCD deploys it to
Kubernetes, and Prometheus, Grafana and Loki monitor it.

## Repo layout
| Folder | Owner | Contents |
|---|---|---|
| `app/` | A | FastAPI service, RAG logic, tests |
| `docker/` | B | Dockerfiles, `docker-compose.yml` |
| `k8s/` | B | Kubernetes manifests |
| `.github/workflows/` | C | CI and CD workflows |
| `gitops/` | C | ArgoCD application config |
| `terraform/` | C | Cloud infrastructure |
| `security/` | D | Scanner configs |
| `monitoring/` | D | Prometheus, Grafana, Loki, alert rules |
| `loadtest/` | D | k6 scripts |
| `docs/` | All | Plan, architecture, report |

## Quick start (filled in during Phase 1)
```bash
cp .env.example .env     # LLM_BACKEND=mock by default
docker compose -f docker/docker-compose.yml up --build
```

## Team
| Member | Role |
|---|---|
| muhammadbaidarb1453-cpu | App and AI |
| abdullah5creates | Containers and Kubernetes |
| MehkaanKhan | CI/CD, GitOps and IaC |
| doopdee | Security and Observability |

See [docs/PLAN.md](docs/PLAN.md) and [CONTRIBUTING.md](CONTRIBUTING.md).

## AI use disclosure
AI tools were used to help plan and draft parts of this project. Every member can
explain every file. Details are in the final report.
