# Kubernetes on kind

Needs Docker, `kubectl` and [`kind`](https://kind.sigs.k8s.io/). Run everything from the repo root.

## Start
```bash
kind create cluster --config k8s/kind-cluster.yaml

# Ingress controller (Contour)
kubectl apply -f https://raw.githubusercontent.com/projectcontour/contour/v1.34.0/examples/render/contour.yaml
kubectl -n projectcontour rollout status deployment/contour --timeout=5m
kubectl -n projectcontour rollout status daemonset/envoy --timeout=5m

# CPU and memory numbers for the autoscaler. kind's kubelet has a self-signed
# certificate, so the second command turns that check off (local use only).
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/download/v0.9.2/components.yaml
kubectl -n kube-system patch deployment metrics-server --type=json -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]'
kubectl -n kube-system rollout status deployment/metrics-server --timeout=5m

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
| `api.yaml` | Deployment and Service for the API |
| `hpa.yaml` | Scales the API between 2 and 5 Pods, based on CPU use |
| `chroma.yaml` | Storage, Deployment and Service for ChromaDB |
| `ingress.yaml` | Routes outside HTTP traffic to the API |
| `secret.example.yaml` | Sample Secret with a fake value. Not deployed. |

## Watch it scale
```bash
kubectl -n secureserve get hpa api -w      # CPU use and number of Pods
kubectl -n secureserve top pods            # CPU and memory per Pod
```
Under load the API grows to at most 5 Pods. About 5 minutes after the load
stops, it goes back to 2.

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
