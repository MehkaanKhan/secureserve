# GitOps with ArgoCD

Git is the source of truth. CI writes each new image tag into
`k8s/kustomization.yaml`, and ArgoCD makes the cluster match Git.

```
merge PR -> CI tests, builds, pushes image :<sha>
         -> CI commits newTag: <sha> to dev
         -> ArgoCD sees the commit and deploys it
```

## Setup (after the kind cluster from k8s/README.md is running)
```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deployment/argocd-server --timeout=5m
kubectl apply -f gitops/application.yaml
kubectl apply -f gitops/monitoring.yaml    # Prometheus, Grafana, Loki, alerts
```

## Open the ArgoCD UI
```bash
kubectl -n argocd port-forward svc/argocd-server 8081:443
# password for user "admin":
kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo
```
Open https://localhost:8081 (accept the self-signed certificate warning).

ArgoCD checks Git about every 3 minutes. Click **Refresh** in the UI to check now.

## Rollback
Full steps and a tested example are in [docs/ROLLBACK.md](../docs/ROLLBACK.md).
Short version: revert the deploy commit and ArgoCD returns to the previous image:
```bash
git checkout dev && git pull
git log --oneline -- k8s/kustomization.yaml   # find the "deploy(k8s)" commit
git checkout -b rollback/<sha>
git revert <deploy-commit>
git push -u origin rollback/<sha>   # open a PR, merge it
```

## Self-heal demo
Deploy a wrong image by hand, as if someone bypassed the pipeline:
```bash
kubectl -n secureserve set image deployment/api api=nginx:latest
kubectl -n secureserve get pods -w
```
ArgoCD sees that the cluster no longer matches Git and switches the image back
within seconds. (The number of Pods is not a good example any more: the HPA in
`k8s/hpa.yaml` controls it, so it is deliberately not set in Git.)

## The GITOPS_TOKEN secret
`dev` is protected, so CI needs a token that may push the tag change:
a fine-grained personal access token of the repo admin, limited to this
repository, with **Contents: Read and write**, saved as the Actions secret
`GITOPS_TOKEN`. The commit is authored as github-actions[bot].
