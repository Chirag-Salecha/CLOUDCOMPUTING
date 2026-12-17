# DynaCascade
Cost-aware topology adaptation for cascading failure prediction in dynamic Kubernetes microservices.

## Run (Windows, Python 3.10+)
    powershell -ExecutionPolicy Bypass -File .\start.ps1             # dashboard
    powershell -ExecutionPolicy Bypass -File .\start.ps1 -Receiver   # second terminal
    powershell -ExecutionPolicy Bypass -File .\start.ps1 -Test       # tests

The dashboard starts on the **simulated** sample (http://localhost:8501).

## Connect your Kind cluster
1. Start the receiver. Allow it through Windows Firewall for private networks only (it has no authentication).
2. Back up your Collector ConfigMap, then merge `collector/otel-collector-snippet.yaml`.
   Add `otlphttp/dynacascade` to the existing exporter list; do not remove your other exporters.
3. Restart the Collector: `kubectl rollout restart deployment/<collector> -n <namespace>`
4. Make sure Online Boutique tracing is on (`ENABLE_TRACING=1`, `COLLECTOR_SERVICE_ADDR=<collector>:4317`
   on services that support it). Not every service emits spans.
5. Generate traffic, choose **Live file**, and press **Reload data**.

If `host.docker.internal` does not resolve inside Kind, use your host's IP address instead.
If services appear as `unknown_service`, add the Collector's `k8sattributes` processor
(needs RBAC) to supply `k8s.deployment.name`, or set `OTEL_SERVICE_NAME` on the deployments.

## Method
- **Topology:** caller to callee edges from parent/child spans. Client spans with no child are
  inferred from `peer.service` or `rpc.service` and counted as inferred.
- **Drift:** 0.5 structure (edge Jaccard distance) + 0.25 traffic share change + 0.25 error change.
- **Adaptive:** refresh when drift >= threshold * (1 + cost / windows since refresh), or at maximum age.
- **Baseline:** refresh every k windows.
- **Cascade:** edge strength = min(1, 0.8 * (0.5 + 0.5 * call share) + error rate); impact spreads
  from a failed callee to its callers.
- **Service risk:** 0.5 blast radius + 0.3 incoming error rate + 0.2 relative latency.

## Limitations
- The weights are untuned design choices. Scores are not probabilities, and prediction accuracy
  has not been validated. Validation needs labelled incidents or controlled fault experiments.
- "Cost" counts refreshes and edges rebuilt. Drift detection still reads every window,
  so this does not show CPU or memory savings.
- Empty windows are skipped, so ages count windows that contain calls.
- Simulation is in memory only and performs no Kubernetes operations.
- The live file grows without rotation and is re-read on reload. Delete it between experiments.

## Data
`data/sample_simulated_traces.jsonl` is synthetic (seed 42, `scripts/generate_sample.py`), with an
injected topology change and payment errors. Never report its results as measurements.
