#!/usr/bin/env bash
# SecureServe: one-time repo setup for the team leader.
#
# Needs: git, GitHub CLI (gh) logged in with `gh auth login`.
#
# Usage (run from the repo root):
#   1. Fill in the usernames below.
#   2. ./scripts/leader-setup.sh init     # create repo, branches, invites, labels, milestones, protection
#   3. Ask all members to ACCEPT the GitHub invite (email or github.com/notifications).
#   4. ./scripts/leader-setup.sh issues   # create and assign every task issue
set -euo pipefail

# ----- EDIT THESE -----
REPO_NAME="secureserve"
VISIBILITY="public"          # public is needed for free branch protection (or use GitHub Pro via Student Pack)
MEMBER_A="muhammadbaidarb1453-cpu"     # App and AI
MEMBER_B="abdullah5creates"     # Containers and Kubernetes
MEMBER_C="MehkaanKhan"     # CI/CD, GitOps and IaC
MEMBER_D="doopdee"     # Security and Observability
# ----------------------

OWNER="$(gh api user --jq .login)"
FULL="$OWNER/$REPO_NAME"

check_names() {
  for u in "$MEMBER_A" "$MEMBER_B" "$MEMBER_C" "$MEMBER_D"; do
    if [[ "$u" == github-user-* ]]; then
      echo "Edit the MEMBER_* usernames at the top of this script first." >&2
      exit 1
    fi
  done
}

fill_placeholders() {
  for f in .github/CODEOWNERS README.md; do
    sed -i.bak \
      -e "s/MEMBER_A/$MEMBER_A/g" -e "s/MEMBER_B/$MEMBER_B/g" \
      -e "s/MEMBER_C/$MEMBER_C/g" -e "s/MEMBER_D/$MEMBER_D/g" "$f"
    rm -f "$f.bak"
  done
}

protect() {
  local branch="$1"
  gh api -X PUT "repos/$FULL/branches/$branch/protection" --input - <<JSON >/dev/null
{
  "required_status_checks": null,
  "enforce_admins": false,
  "required_pull_request_reviews": { "required_approving_review_count": 1, "dismiss_stale_reviews": true },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false
}
JSON
  echo "  protected $branch"
}

init() {
  check_names
  echo "== Filling usernames"
  fill_placeholders

  echo "== Creating repo $FULL"
  [[ -d .git ]] || git init -b main
  git add .
  git commit -m "chore: initial project skeleton" || true
  gh repo create "$FULL" "--$VISIBILITY" --source . --remote origin --push \
    --description "DevSecOps and GitOps pipeline for a self-hosted LLM service (CSC-341)"

  echo "== Creating dev branch"
  git checkout -b dev
  git push -u origin dev
  gh repo edit "$FULL" --default-branch dev --delete-branch-on-merge --enable-squash-merge=false

  echo "== Inviting members"
  for u in "$MEMBER_A" "$MEMBER_B" "$MEMBER_C" "$MEMBER_D"; do
    [[ "$u" == "$OWNER" ]] && continue
    gh api -X PUT "repos/$FULL/collaborators/$u" -f permission=push >/dev/null
    echo "  invited $u"
  done

  echo "== Labels"
  gh label create "area:app"        --color 1f77b4 --repo "$FULL" --force
  gh label create "area:containers" --color ff7f0e --repo "$FULL" --force
  gh label create "area:cicd"       --color 2ca02c --repo "$FULL" --force
  gh label create "area:security"   --color d62728 --repo "$FULL" --force
  gh label create "area:monitoring" --color 9467bd --repo "$FULL" --force
  gh label create "area:docs"       --color 8c564b --repo "$FULL" --force

  echo "== Milestones"
  ms "Phase 1: Foundation"      "2026-12-24"
  ms "Phase 2: Security + K8s"  "2026-12-29"
  ms "Phase 3: Excellence"      "2027-01-02"
  ms "Phase 4: Freeze + Demo"   "2027-01-05"

  echo "== Branch protection"
  protect main
  protect dev

  echo
  echo "Done. Ask everyone to accept the invite, then run: ./scripts/leader-setup.sh issues"
}

ms() {
  gh api "repos/$FULL/milestones" -f title="$1" -f due_on="${2}T18:00:00Z" >/dev/null
  echo "  milestone: $1"
}

task() { # task <assignee> <label> <milestone> <title> <body>
  gh issue create --repo "$FULL" --assignee "$1" --label "$2" --milestone "$3" --title "$4" --body "$5" >/dev/null
  echo "  [$1] $4"
}

issues() {
  check_names
  local P1="Phase 1: Foundation" P2="Phase 2: Security + K8s" P3="Phase 3: Excellence" P4="Phase 4: Freeze + Demo"

  echo "== Phase 1"
  task "$MEMBER_A" area:app        "$P1" "FastAPI service with /ask, /health, /metrics (mock mode)" "LLM_BACKEND=mock returns a fixed answer. Expose Prometheus metrics."
  task "$MEMBER_A" area:app        "$P1" "pytest tests for all endpoints" "Tests must run with mock backend, no network."
  task "$MEMBER_B" area:containers "$P1" "Multi-stage Dockerfile for the API" "Non-root user, slim base image, healthcheck."
  task "$MEMBER_B" area:containers "$P1" "docker-compose.yml: api, chroma, ollama, volumes, healthchecks" "Ollama only starts with the 'llm' profile."
  task "$MEMBER_C" area:cicd       "$P1" "CI workflow: lint, test, build, push to GHCR" "Triggers on push and PR. Image tagged with commit SHA."
  task "$MEMBER_D" area:monitoring "$P1" "Prometheus + Grafana in Compose with a first dashboard" "Scrape api /metrics. Dashboard: requests, latency, errors."

  echo "== Phase 2"
  task "$MEMBER_A" area:app        "$P2" "RAG: ingest docs into ChromaDB and retrieve context" "Small sample docs in app/data/docs."
  task "$MEMBER_B" area:containers "$P2" "K8s manifests on kind: Deployment, Service, Ingress, ConfigMap, Secret" "Kustomize base in k8s/."
  task "$MEMBER_C" area:cicd       "$P2" "ArgoCD on kind + CI bumps image tag in k8s/ (GitOps)" "ArgoCD auto-sync with self-heal."
  task "$MEMBER_D" area:security   "$P2" "Security gates in CI: Gitleaks, Semgrep, Trivy, SBOM (Syft)" "Fail on secrets and on CRITICAL/HIGH CVEs. Upload SBOM as artifact."

  echo "== Phase 3"
  task "$MEMBER_A" area:app        "$P3" "Real Ollama backend + LLM metrics (tokens/sec, latency)" "Model qwen2.5:0.5b. Keep mock as fallback."
  task "$MEMBER_B" area:containers "$P3" "HPA, resource requests/limits, rolling update strategy" "Show scaling under k6 load."
  task "$MEMBER_C" area:cicd       "$P3" "Terraform: cloud VM + network; GitOps rollback via git revert" "Document rollback in docs/ROLLBACK.md."
  task "$MEMBER_D" area:monitoring "$P3" "Alert rules (error rate, latency, pod down) + Loki logs + k6 script" "Alerts to Discord webhook."

  echo "== Phase 4 (everyone)"
  for u in "$MEMBER_A" "$MEMBER_B" "$MEMBER_C" "$MEMBER_D"; do
    task "$u" area:docs "$P4" "Write your section of the report and README" "Explain your area so any member could answer viva questions on it."
  done
  task "$MEMBER_C" area:docs       "$P4" "Destroy cloud resources after demo" "terraform destroy, delete images if needed."
  task "$MEMBER_D" area:docs       "$P4" "Architecture diagram" "docs/architecture.png, used in README and report."

  echo
  echo "Done. See: https://github.com/$FULL/issues"
}

case "${1:-}" in
  init)   init ;;
  issues) issues ;;
  *) echo "Usage: $0 init | issues"; exit 1 ;;
esac
