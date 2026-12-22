# Experiment 7 — Implementation Status

## Status: Successfully deployed and invoked

| Milestone | Status | Evidence / notes |
|---|---|---|
| Add OpenFaaS Helm repository | Complete | `openfaas` repo added |
| Install OpenFaaS via Helm | Complete | Chart version 15.0.18; release deployed in `openfaas` |
| Verify platform pods | Complete | Gateway, NATS, queue-worker, Prometheus, Alertmanager observed Running |
| Install faas-cli and pull template | Complete | `python3-http` template pulled |
| Create `hello-cloud` function | Complete | Python handler returns expected message |
| Build function image | Complete | Image `hello-cloud:latest` built |
| Publish image to Docker Hub | Complete | `sankalppatil2772/hello-cloud:latest` pushed |
| Deploy function | Complete | OpenFaaS CLI reported HTTP 202; function pod Running in `openfaas-fn` |
| Invoke function | Complete | Output: `Hello from OpenFaaS!` |

## Configuration notes

- kind cluster context: `kind-student-cluster`
- Kubernetes cluster name: `student-cluster`
- OpenFaaS namespace: `openfaas`
- Function namespace: `openfaas-fn`
- Local gateway address: `http://127.0.0.1:8080`
- Gateway access established using `kubectl -n openfaas port-forward svc/gateway 8080:8080`

## Commands used (reference)

```bash
helm repo add openfaas https://openfaas.github.io/faas-netes/
helm repo update

helm upgrade openfaas --install openfaas/openfaas \
  --namespace openfaas \
  --set basic_auth=true \
  --set serviceType=ClusterIP \
  --set gateway.replicas=1 \
  --set queueWorker.replicas=1 \
  --wait --timeout 10m

kubectl -n openfaas port-forward svc/gateway 8080:8080
faas-cli deploy -f stack.yaml
kubectl get pods -n openfaas-fn
curl http://127.0.0.1:8080/function/hello-cloud
```

Expected response:

```text
Hello from OpenFaaS!
```
