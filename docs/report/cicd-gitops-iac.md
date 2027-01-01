# CI/CD, GitOps and IaC (Member C: Mehkaan Khan, team lead)

## What I built
The path from a merged pull request to a running service, plus the repository rules the team
works under. Work was split into issues, each delivered as a pull request reviewed by another
member: #5 (CI pipeline, PR #24), #9 (ArgoCD and GitOps, PR #27) and #13 (rollback guide,
PR #30, and Terraform on Azure, PR #32).

```
PR -> CI: lint, tests, security scans, build, scan image, push :<sha> to GHCR
merge into dev -> bot commits newTag: <sha> to k8s/kustomization.yaml
               -> ArgoCD syncs the cluster to Git (rolling update, zero downtime)
```

## Repository setup
A setup script (`scripts/leader-setup.sh`) created the repository, the `main` and `dev`
branches, labels, four phase milestones and 22 issues assigned to their owners. `main` and
`dev` are protected: every change needs a pull request with one approval from another member.
`CODEOWNERS` makes each folder's owner its reviewer, and squash merging is off so every
member's own commits stay in the history.

## CI pipeline (GitHub Actions)
`.github/workflows/ci.yaml` runs on every pull request and every push to `dev` and `main`.
The `lint-test` job runs `ruff` and the pytest suite with `LLM_BACKEND=mock`, so no model is
needed in CI. `build-push` builds the image with Buildx and pushes it to GHCR only on a push,
never from a pull request, so unreviewed code never reaches the registry. Images are tagged
with the full commit SHA (the exact version GitOps deploys) and the branch name.

Zainab's review of PR #24 changed three things before it merged: a branch tag replaced the
ambiguous `latest`, runs are cancelled only on pull requests so a quick second merge cannot
skip publishing an image, and `packages: write` moved from the whole workflow into the one
job that needs it. Her security gates (Gitleaks, Semgrep, Trivy, SBOM) were later added to
the same workflow; my deploy job runs only after the image has passed the scan. I also added
a `terraform` job that runs `terraform fmt -check` and `terraform validate` on every change.

## GitOps with ArgoCD
`gitops/application.yaml` tells ArgoCD to keep the cluster equal to `k8s/` on the `dev`
branch, with automatic sync, `prune` and `selfHeal`. After a merge, the `update-manifest`
job writes the new SHA into `newTag` and commits it as `github-actions[bot]`. Because `dev`
is protected, this push uses a fine-grained token limited to this repository with Contents
write (`GITOPS_TOKEN`). The commit message ends in `[skip ci]`, so the tag change does not
start another run.

Verified end to end on a kind cluster: merging PR #27 produced the bot commit `8f74b34`,
ArgoCD synced to it, and the `api` Deployment rolled from revision 1 to revision 2 with the
old ReplicaSet kept for rollback. Self-heal was tested by scaling `api` to 5 by hand: ArgoCD
set it back to 2 within about a second. After Abdullah added the HPA, the replica count left
Git, so the self-heal demo now deploys a wrong image by hand instead.

## Rollback
Rollback is a `git revert` of the bot's deploy commit, merged through a pull request, so Git
stays the single source of truth and the rollback is reviewed and recorded
(`docs/ROLLBACK.md`). `kubectl rollout undo` would be undone by self-heal within seconds.

While writing the guide I found a real flaw: merging the revert would trigger CI, which would
rebuild `dev` (still containing the bad code) and redeploy the bad version, undoing the
rollback. The fix is a `paths-ignore` rule, so a push that changes only the kustomization tag,
`docs/` or README files builds nothing. Baidar's review caught that my first pattern,
`**/*.md`, also matched his RAG documents in `app/data/docs`, so editing a document would
not rebuild the image; it was narrowed to README files.

<!-- Fill in after the rehearsal: date, revert PR number and time to recover. -->
Rollback rehearsal: _to be recorded in `docs/ROLLBACK.md`._

## Terraform on Azure
`terraform/` creates a resource group, virtual network, firewall (NSG), static public IP and
an Ubuntu 24.04 VM on Azure for Students. HTTP is open; SSH is allowed only from the
admin's own IP, and a variable check rejects `0.0.0.0/0`. Login is by SSH key only. On first
boot, cloud-init installs Docker, starts the API and Chroma from the GHCR image, and a
systemd timer pulls `:dev` every five minutes, so each merge also reaches the VM. The
deployment was verified from a browser: `/health` answered from the VM's public IP, and the
resources were destroyed afterwards to save credit.

Problems met on the way, all fixed:
- **Region policy.** The first apply failed with `RequestDisallowedByAzure`. Azure for
  Students allows only five regions for this subscription, found with
  `az policy assignment list`.
- **VM capacity.** In `germanywestcentral`, the B1s size failed with `SkuNotAvailable`.
  `az vm list-skus` showed no usable B-series size there, so the defaults became
  `koreacentral` and `Standard_B2ts_v2`, and the README explains how to check.
- **State drift.** Moving regions deleted and recreated resources with the same names within
  seconds. Azure briefly returned stale results, Terraform reported an inconsistent result,
  and its state lost track of two resources that did exist. Deleting the resource group,
  refreshing the state and applying again gave a clean result (8 added).
- **Plan file in Git.** A saved `tfplan` was committed by mistake. It held the subscription ID,
  my home IP and the SSH public key: no passwords, but the repository is public. It was
  removed from the branch history before merging and added to `.gitignore`.

## Reviews
As lead I reviewed and merged most pull requests. One review found that
`docker/Dockerfile.dockerignore` excluded `app/data/`, so the RAG documents never reached the
image and `/ask` would find nothing in Docker, Kubernetes or Azure. The tests ran from source,
so they could not catch it; Baidar fixed it in PR #31 before merge. On kind, the Ingress
stayed "Progressing" in ArgoCD because Contour reported no address; starting Contour with
`--ingress-status-address=127.0.0.1` fixed it.

## Limitations
- The deploy commit is pushed with a personal token of the repository admin. A GitHub App or
  deploy key would tie it to the pipeline instead of a person.
- The bot's tag commit goes straight to `dev` without review, by design, so deploys need no
  manual step.
- The Kubernetes cluster is local (kind). The Azure VM runs Docker Compose and follows `:dev`
  on a timer; it is not managed by ArgoCD.
- Terraform state is stored locally, not in a shared backend, and the VM serves plain HTTP.

## AI use
Claude helped plan the pipeline and draft the workflow, ArgoCD, Terraform and documentation
files, reviewed teammates' pull requests with me, and drafted this section. I ran, tested and
debugged every change myself, including the Azure deployment, and can explain each file.
