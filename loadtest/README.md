# Load test

`ask.js` lets 50 users ask questions for 4 minutes. It fails if 1% or more of the
requests fail, or if p95 latency is 1 second or more.

k6 runs in Docker, so there is nothing to install. Use Git Bash, from the repo root.

**Kubernetes (kind)**, through the Ingress:
```bash
docker run --rm -i --network kind -e BASE_URL=http://secureserve-control-plane grafana/k6:2.4.0 run - < loadtest/ask.js
```
Watch the API scale from 2 to 5 Pods in a second terminal:
```bash
kubectl -n secureserve get hpa api -w
```

**Docker Compose:**
```bash
docker run --rm -i --network secureserve_default -e BASE_URL=http://api:8000 grafana/k6:2.4.0 run - < loadtest/ask.js
```

Add `-e USERS=100` for more users. With the real model, use far fewer (for example
`-e USERS=3`), because it answers only a few questions at a time.
