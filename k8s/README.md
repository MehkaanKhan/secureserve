# Kubernetes on kind

Needs Docker, `kubectl` and [`kind`](https://kind.sigs.k8s.io/). Run everything from the repo root.

## Start
```bash
kind create cluster --config k8s/kind-cluster.yaml

# Ingress controller (Contour)
kubectl apply -f https://raw.githubusercontent.com/projectcontour/contour/v1.34.0/examples/render/contour.yaml
kubectl -n projectcontour rollout status deployment/contour --timeout=5m
kubectl -n projectcontour rollout status daemonset/envoy --timeout=5m

# The app
kubectl apply -k k8s
kubectl -n secureserve rollout status deployment/chroma --timeout=5m
kubectl -n secureserve rollout status deployment/api --timeout=5m
```

Open <http://localhost:8080/docs>, or `/health` and `/metrics` on the same address.

## Files
| File | What it does |
|---|---|
| `kind-cluster.yaml` | Settings for the local cluster. Not deployed. |
| `kustomization.yaml` | Lists what to deploy, builds the ConfigMap, sets the api image tag |
| `namespace.yaml` | The `secureserve` namespace |
| `api.yaml` | Deployment (2 Pods) and Service for the API |
| `chroma.yaml` | Storage, Deployment and Service for ChromaDB |
| `ingress.yaml` | Routes outside HTTP traffic to the API |
| `secret.example.yaml` | Sample Secret with a fake value. Not deployed. |

## Run a local build instead of the CI image
```bash
docker build -f docker/Dockerfile -t secureserve-api:local .
kind load docker-image secureserve-api:local --name secureserve
kubectl -n secureserve set image deployment/api api=secureserve-api:local
```
`kubectl apply -k k8s` switches back to the CI image.

## Delete
```bash
kind delete cluster --name secureserve   # also deletes Chroma's data
```
