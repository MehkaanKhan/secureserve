# Security gates

CI runs these on every push and PR to `dev` and `main`. If a gate fails, the
image is not pushed, so ArgoCD has nothing new to deploy.

| Tool | Checks | Fails when |
|---|---|---|
| Gitleaks | Full Git history | A password, key or token is found |
| Semgrep | Python, Dockerfile, K8s manifests, workflows | Any rule matches |
| Trivy | OS and Python packages in the image | A HIGH or CRITICAL CVE has a fix available |
| Syft | Everything in the image | Never: it only writes the SBOM |

The order is: tests, Gitleaks and Semgrep in parallel, then build, Syft, Trivy, push.
Tool versions are pinned in `.github/workflows/ci.yaml`. Trivy rules are in
`trivy.yaml`. The SBOM is under **Artifacts** on each CI run page.

## When a gate fails

- **Gitleaks:** revoke the key first, because it must be treated as leaked.
  Deleting it in a new commit is not enough: it stays in the history.
- **Semgrep:** fix the code. For a false positive, add `# nosemgrep: <rule-id>`
  to the line with a comment that says why.
- **Trivy:** upgrade the package to the "Fixed Version" in the report, or
  rebuild on a newer base image.

## Run locally

From the repo root in Git Bash:

```bash
export MSYS_NO_PATHCONV=1   # stops Git Bash from rewriting container paths
docker run --rm -v "$(pwd -W):/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1 git /repo --redact -v
docker run --rm -v "$(pwd -W):/src:ro" -w /src semgrep/semgrep:1.190.0 semgrep scan --error --metrics=off \
  --config p/python --config p/dockerfile --config p/kubernetes --config p/github-actions
```
