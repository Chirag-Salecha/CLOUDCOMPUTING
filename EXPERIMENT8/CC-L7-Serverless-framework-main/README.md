# CC-L7 Serverless Framework — OpenFaaS on Kubernetes

**Cloud Computing Lab | Experiment 7**  
Deploy and invoke a Python HTTP function with OpenFaaS running on a local Kubernetes cluster (kind).

## Experiment objective

Set up an OpenFaaS serverless platform on Kubernetes, create a Python HTTP function, build its container image, publish the image to Docker Hub, deploy the function, and validate the HTTP response.

## Implementation summary

- Kubernetes: kind cluster `student-cluster` (Kubernetes v1.37.0 node images)
- OpenFaaS chart: `openfaas/openfaas`, chart version **15.0.18**
- Helm: **v3.22.2**
- Function template: `python3-http`
- Function: `hello-cloud`
- Image: `docker.io/sankalppatil2772/hello-cloud:latest`
- Gateway: `http://127.0.0.1:8080` via kubectl port-forward
- Function namespace: `openfaas-fn`

## Architecture

```text
Client (faas-cli / curl)
        |
        | HTTP :8080 (kubectl port-forward)
        v
OpenFaaS Gateway (namespace: openfaas)
        |
        | Kubernetes service discovery
        v
hello-cloud function Pod (namespace: openfaas-fn)
        |
        v
Python HTTP handler -> "Hello from OpenFaaS!"
```

Supporting OpenFaaS components observed running: gateway, NATS, queue-worker, Prometheus, and Alertmanager.

## Repository layout

```text
.
├── README.md
├── stack.yaml
├── hello-cloud/
│   ├── handler.py
│   └── requirements.txt
├── docs/
│   └── implementation-status.md
└── screenshots/
    └── README.md
```

## Function implementation

The handler is intentionally simple for the first deployment verification:

```python
def handle(event, context):
    return {
        "statusCode": 200,
        "body": "Hello from OpenFaaS!"
    }
```

## Deployment configuration

The `stack.yaml` file configures the OpenFaaS provider and the function image. The image is public on Docker Hub, as required by the OpenFaaS Community Edition license for this setup.

## Reproduce the experiment

Prerequisites: Docker Desktop, kind, kubectl, Helm, faas-cli, WSL Ubuntu (or compatible Linux shell), and a Docker Hub account.

1. Ensure Docker Desktop is running and the kind cluster is available.
2. Configure Kubernetes context and gateway port-forward:

   ```bash
   export KUBECONFIG=/mnt/c/Users/<windows-user>/.kube/config
   kubectl config use-context kind-student-cluster
   kubectl -n openfaas port-forward svc/gateway 8080:8080
   ```

3. In a second terminal, set gateway and log in:

   ```bash
   export OPENFAAS_URL=http://127.0.0.1:8080
   PASSWORD=$(kubectl -n openfaas get secret basic-auth -o jsonpath="{.data.basic-auth-password}" | base64 -d)
   faas-cli login --username admin --password "$PASSWORD"
   unset PASSWORD
   ```

4. Deploy the function:

   ```bash
   faas-cli deploy -f stack.yaml
   kubectl get pods -n openfaas-fn
   ```

5. Invoke and verify:

   ```bash
   faas-cli invoke hello-cloud
   # Enter a request body, for example: {}
   ```

   Or call the endpoint directly:

   ```bash
   curl http://127.0.0.1:8080/function/hello-cloud
   ```

   Expected response body:

   ```text
   Hello from OpenFaaS!
   ```

## Experiment results

- Helm installation completed successfully (`STATUS: deployed`).
- OpenFaaS core deployments reached `1/1 AVAILABLE`; pods were Running.
- Function deployment returned **HTTP 202 Accepted**.
- Function Pod `hello-cloud` in `openfaas-fn` reached **1/1 Running**.
- Invocation returned the expected body: **Hello from OpenFaaS!**

See [implementation status](docs/implementation-status.md) for the recorded checkpoints and [screenshots guide](screenshots/README.md) for evidence to add.

## Security notes

- Do not commit passwords, Docker Hub personal access tokens (PATs), kubeconfig files, or local credential stores.
- OpenFaaS gateway authentication is enabled (`basic_auth=true`).
- The gateway is accessed locally through port-forwarding in this lab; do not expose it publicly without suitable security controls.

## Repository

`https://github.com/Sankalp2772/CC-L7-Serverless-framework`
