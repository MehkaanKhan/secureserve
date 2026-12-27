# Rollback

SecureServe uses **GitOps**, so Git decides what runs. To roll back, change Git
back; ArgoCD then makes the cluster match. Rolling back directly in the cluster
does not last: ArgoCD's self-heal would undo it.

## How a version reaches the cluster
Every merge into `dev` creates two commits:

1. The merge commit, for example `Merge pull request #28 ...`
2. A bot commit, `deploy(k8s): api image <sha> [skip ci]`, which sets
   `newTag: <sha>` in `k8s/kustomization.yaml`

The bot commit is the deployment. Reverting it restores the previous image.

## Roll back a bad release (normal case)
```bash
git checkout dev && git pull

# 1. Find the deploy commit of the bad release
git log --oneline -- k8s/kustomization.yaml

# 2. Revert it on a branch (dev is protected)
git checkout -b rollback/<short-sha>
git revert --no-edit <deploy-commit>
git push -u origin rollback/<short-sha>
gh pr create --base dev --title "revert: roll back api to previous image" --body "Rollback of <deploy-commit>"
```
3. Get one approval and merge. In an emergency, the repo admin can merge
   without waiting for the review.
4. In ArgoCD, click **Refresh**. The app syncs to the revert commit and the
   `api` Deployment rolls back to the previous ReplicaSet with zero downtime
   (`maxUnavailable: 0`).

The revert changes only `k8s/kustomization.yaml`, which CI ignores on push
(`paths-ignore` in `.github/workflows/ci.yaml`). So no new image is built and the
bot does not redeploy the bad code: the previous image is already in GHCR.

The bad code is still in `dev`, so the next merge would deploy it again. Fix it
or revert it (next section) before merging anything else.

## Check that it worked
```bash
kubectl -n secureserve get deployment api -o jsonpath='{.spec.template.spec.containers[0].image}'; echo
kubectl -n secureserve rollout history deployment/api
```
The image tag should be the previous SHA. ArgoCD shows **Synced / Healthy**, and
**History and Rollback** lists the revert commit.

## Roll back a code change
If the problem is in the code itself, revert the merge commit of that PR
instead (`git revert -m 1 <merge-commit>`). CI then tests, scans and builds a
new image, and the bot deploys it. This is slower but keeps `dev` free of the
bad code.

## Why not `kubectl rollout undo` or the ArgoCD Rollback button?
Both change the cluster without changing Git. `kubectl rollout undo` is undone
by self-heal within seconds, and ArgoCD's own Rollback button only works after
turning auto-sync off. Using `git revert` keeps Git as the single source of
truth and leaves a reviewed record of who rolled back what and why.

## Tested example
<!-- Fill in after the rehearsal: date, bad commit, revert PR number, time taken. -->
| Date | Bad release | Revert PR | Time to recover |
|---|---|---|---|
| | | | |
