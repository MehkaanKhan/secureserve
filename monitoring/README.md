# Monitoring

```
API Pods --metrics--> Prometheus --alerts--> Alertmanager --> Discord
API Pods --logs-----> Alloy -----> Loki
Grafana shows both: metrics from Prometheus, logs from Loki
```

## Discord webhook
In Discord: channel settings > Integrations > Webhooks > New Webhook > Copy URL.
The URL is a secret: anyone who has it can post in the channel. Never commit it.
Without it everything still runs, but alerts only show on the web pages.

## Docker Compose
Put `DISCORD_WEBHOOK_URL=<URL>` in `.env`, then from the repo root:
```bash
docker compose -f docker/docker-compose.yml up --build
```
Grafana: <http://localhost:3000> (first login `admin` / `admin`),
Prometheus: <http://localhost:9090/alerts>, Alertmanager: <http://localhost:9093>.

## Kubernetes
Start the cluster and the app first, see [k8s/README.md](../k8s/README.md). Then:
```bash
kubectl apply -k monitoring
kubectl -n monitoring create secret generic alertmanager-discord --from-literal=webhook_url='<URL>'
kubectl -n monitoring get pods
```
After this is merged into `dev`, ArgoCD can do the first step:
`kubectl apply -f gitops/monitoring.yaml`. The Secret is always created by hand.

Open the pages (each command keeps running, so use one terminal per page):
```bash
kubectl -n monitoring port-forward svc/grafana 3000:3000
kubectl -n monitoring port-forward svc/prometheus 9090:9090
kubectl -n monitoring port-forward svc/alertmanager 9093:9093
```
Metrics and logs are lost when the Prometheus or Loki Pod restarts. That is
enough for a demo.

### Why Prometheus scrapes Pods and not the Service
Each API Pod counts only its own requests. The Service sends every scrape to a
random Pod, so the numbers would jump between Pods. Prometheus therefore asks
Kubernetes for the list of Pods and scrapes each one. Dashboards and alerts add
the Pods together with `sum(rate(...))`.

## Alerts
| Alert | Fires when | For |
|---|---|---|
| `ApiPodDown` | A Pod does not answer Prometheus | 1 min |
| `ApiDown` | No Pod answers | 1 min |
| `HighErrorRate` | More than 5% of requests return a 5xx | 1 min |
| `HighLatency` | p95 of `/ask` is above 1 second. Skipped while Ollama answers | 1 min |
| `HighLlmLatency` | p95 of the Ollama model is above 10 seconds | 1 min |

Test the rules without a cluster:
```bash
docker run --rm -v "/$PWD/monitoring/prometheus:/p" -w //p --entrypoint promtool prom/prometheus:v3.17.0 test rules alerts_test.yml
```

## Show an alert in the demo
A release with a broken image: the old Pods keep answering, the new one never
starts, and `ApiPodDown` reaches Discord after about 1.5 minutes. Set `newTag` in
`k8s/kustomization.yaml` to a tag that does not exist, through a PR. Then roll back
with `git revert`, see [docs/ROLLBACK.md](../docs/ROLLBACK.md), and the alert clears.

In Compose: `docker compose -f docker/docker-compose.yml stop api` fires `ApiDown`.

## Search the logs
Grafana > Explore > Loki:
```
{app="api"}                      all API logs
{app="api"} |= "ERROR"           only lines with ERROR
{app="api"} |= "/ask"            only questions
```
Successful `/health` and `/metrics` lines are dropped, because they would hide the rest.

## Files
| Path | What it does |
|---|---|
| `prometheus/prometheus.yml` | Prometheus settings for Compose |
| `prometheus/prometheus-k8s.yml` | Prometheus settings for Kubernetes: finds every API Pod |
| `prometheus/alerts.yml`, `alerts_test.yml` | Alert rules and their tests |
| `alertmanager/alertmanager.yml` | Sends alerts to Discord |
| `alloy/*.alloy` | Collects logs, one file for Compose and one for Kubernetes |
| `loki/loki.yml` | Stores logs for 7 days |
| `grafana/` | Data sources and dashboard |
| `k8s/`, `kustomization.yaml` | Kubernetes manifests |
