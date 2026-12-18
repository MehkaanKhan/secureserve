# Contributing

## Branches
- `main`: protected, only receives PRs from `dev` (releases)
- `dev`: protected, integration branch
- Feature branches: `<area>/<short-name>`, for example `app/health-endpoint`, `k8s/hpa`, `ci/trivy-gate`

## Workflow
1. Pick your issue from the board (it is already assigned to you).
2. `git checkout dev && git pull && git checkout -b <area>/<short-name>`
3. Commit small and often from **your own account**.
4. Open a PR into `dev` and link the issue (`Closes #12`).
5. Another member reviews and approves. Never merge your own PR.

## Commit messages
`type(area): short summary`, for example:
- `feat(app): add /health endpoint`
- `ci(security): add trivy image scan`
- `fix(k8s): correct service port`
- `docs(readme): add setup steps`

## Rules
- No direct pushes to `main` or `dev`.
- Never commit real secrets. Use `.env` (ignored) and GitHub Secrets.
- Read every PR you approve: the viva can ask anyone about any file.
- If you used AI for a change, say so in the PR description.
