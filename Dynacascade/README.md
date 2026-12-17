# DynaCascade
### Cost-Aware Topology Adaptation for Cascading Failure Prediction in Dynamic Kubernetes Microservices

<p align="center">
  <strong>Cloud Computing & Microservices Observability Project</strong><br>
  KLE Technological University | Academic Year 2026–2027
</p>

---

## 1. Overview

DynaCascade is a Kubernetes-based microservices observability and topology analysis prototype designed to study dynamic service dependencies and potential cascading failures.

Modern cloud-native applications consist of multiple microservices that communicate through network requests. When a downstream service experiences errors or increased latency, its impact may propagate to upstream services.

DynaCascade uses **OpenTelemetry distributed traces** to discover runtime service dependencies, construct directed dependency graphs, monitor topology changes and analyze potential failure propagation.

Its main contribution is a **cost-aware adaptive topology refresh mechanism** that aims to reduce unnecessary graph reconstruction while maintaining useful dependency information.

## 2. Key Features

- **Live Telemetry Collection:** Collects distributed traces from Kubernetes-hosted microservices using OpenTelemetry.
- **Runtime Dependency Discovery:** Builds directed caller-to-callee service graphs from distributed trace relationships.
- **Client-Span Inference:** Infers downstream service dependencies when server-side spans are unavailable.
- **Topology Drift Detection:** Measures structural, traffic-distribution and error-rate changes.
- **Adaptive Graph Refresh:** Uses a cost-adjusted threshold to decide when to refresh the dependency graph.
- **Periodic Baseline:** Compares adaptive refresh with fixed-interval periodic refresh.
- **Heuristic Risk Scoring:** Ranks services using blast radius, error rate and normalized latency.
- **Cascade Simulation:** Performs in-memory reverse-dependency failure propagation.
- **Interactive Dashboard:** Visualizes service dependencies, refresh comparisons, risk scores and simulation results.

## 3. System Architecture

```text
       Kubernetes / Kind Cluster
                  |
          Online Boutique
          Microservices
                  |
          OpenTelemetry
             Collector
                  |
             OTLP / HTTP
                  |
          Python Trace Receiver
             Port 4319
                  |
          Trace Processing
                  |
       Dependency Graph Builder
                  |
          Topology Drift
                  |
        Adaptive Refresh Engine
                  |
        Risk & Cascade Analysis
                  |
         Streamlit Dashboard
             Port 8501
```

The architecture consists of two main parts:

**Kubernetes Telemetry Plane**
- Runs the Online Boutique microservices application.
- Collects distributed traces using OpenTelemetry.
- Exports trace data through the OTLP pipeline.

**Host Analysis Plane**
- Receives OTLP/HTTP JSON trace batches.
- Parses spans and extracts service dependencies.
- Constructs and updates the dependency graph.
- Calculates topology drift and heuristic risk scores.
- Performs in-memory cascade simulations.
- Displays results through Streamlit.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core processing and analysis |
| Streamlit | Interactive dashboard |
| Kubernetes | Microservices orchestration |
| Kind | Local Kubernetes cluster |
| Docker | Container runtime |
| OpenTelemetry | Distributed trace collection |
| NetworkX | Dependency graph analysis |
| Plotly | Data visualization |
| Pytest | Unit testing |

## 5. Algorithms and Mathematical Models

### 5.1 Runtime Dependency Graph

The system represents service dependencies using a directed graph:

\[
G_t=(V_t,E_t,A_t)
\]

Where:

- \(V_t\): Set of microservices.
- \(E_t\): Directed service communication edges.
- \(A_t\): Edge attributes such as calls, errors and latency.

Parent-child span relationships are used to identify service communication. Client-span information can also be used to infer downstream services.

### 5.2 Composite Topology Drift

DynaCascade combines three drift measurements:

\[
D_t=0.5D_s+0.25D_c+0.25D_e
\]

Where:

- \(D_s\): Structural edge Jaccard distance.
- \(D_c\): Traffic-share change.
- \(D_e\): Error-rate change.

Structural changes receive 50% weight, while traffic and error changes receive 25% each.

### 5.3 Cost-Aware Adaptive Refresh

The adaptive refresh mechanism uses:

\[
D_t\geq\tau(1+C/W)
\]

A refresh also occurs when the maximum graph age is reached.

Where:

- \(D_t\): Current topology drift.
- \(\tau\): Base drift threshold.
- \(C\): Refresh cost parameter.
- \(W\): Windows since the previous refresh.

The cost-adjusted threshold discourages unnecessary refreshes soon after a graph rebuild.

### 5.4 Heuristic Risk Scoring

\[
R_i=0.5B_i+0.3E_i+0.2L_i
\]

Where:

- \(B_i\): Blast-radius component.
- \(E_i\): Error component.
- \(L_i\): Normalized latency component.

These scores are heuristic indicators, not calibrated failure probabilities.

### 5.5 Cascade Edge Strength

\[
S_{ij}=\min(1,0.8(0.5+0.5C_{ij})+E_{ij})
\]

The cascade simulator uses dependency relationships and edge strength to model potential failure propagation.

The simulation is performed in memory and does not shut down actual Kubernetes services.

## 6. Project Structure

```text
DynaCascade/
│
├── app.py
├── README.md
├── requirements.txt
├── start.ps1
├── conftest.py
│
├── collector/
│
├── dynacascade/
│   ├── __init__.py
│   ├── traces.py
│   ├── topology.py
│   └── risk.py
│
├── scripts/
│   ├── receiver.py
│   └── generate_sample.py
│
├── data/
│   └── sample_simulated_traces.jsonl
│
└── tests/
    └── test_core.py
```

*The structure above shows the main application components; additional files may exist in individual folders.*

## 7. Installation and Setup

### Prerequisites

- Windows, Linux or macOS
- Python 3.13 environment
- Docker Desktop
- Kubernetes CLI (`kubectl`)
- Kind
- A running Kubernetes cluster with the required microservices and OpenTelemetry configuration

### Step 1: Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd DynaCascade
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Start the trace receiver

```bash
python scripts/receiver.py
```

The receiver accepts OTLP/HTTP JSON data on port `4319`.

### Step 5: Start the dashboard

Open another terminal:

```bash
streamlit run app.py
```

Open the dashboard:

```text
http://localhost:8501
```

### Step 6: Access the Online Boutique application

If the Kubernetes frontend service is deployed:

```bash
kubectl port-forward -n dynacascade svc/frontend 8080:80
```

Open:

```text
http://localhost:8080
```

Keep the receiver and dashboard running while collecting live telemetry.

## 8. Experimental Evaluation

DynaCascade was evaluated using a local Kind Kubernetes cluster running the Online Boutique microservices workload.

### Live Trace Collection

| Metric | Observed result |
|---|---:|
| Total observed spans | 8,971 |
| Observation windows | 9 |
| Window duration | 60 seconds |
| Observed graph nodes | 8 |
| Observed graph edges | 7 |

### Adaptive vs Periodic Refresh

| Metric | Adaptive | Periodic |
|---|---:|---:|
| Observation windows | 9 | 9 |
| Refreshes | 1 | 2 |
| Edges processed | 7 | 14 |
| Mean staleness | 0.0277 | 0.0217 |
| Mean edge mismatch | 0 | 0 |

**Key observation:** Adaptive refresh reduced the number of graph refreshes and processed edges by 50% in this experiment, with a modest increase in mean staleness.

Both approaches recorded zero mean edge mismatch in the observed nine-window experiment.

### Cascade Simulation

| Parameter | Result |
|---|---|
| Failure seed | `paymentservice` |
| Affected service | `unknown_service:checkoutservice` |
| Simulated impact score | 0.428 |

This is an in-memory what-if simulation, not a real service failure.

## 9. Testing

The implementation was validated using Pytest.

Run the tests:

```bash
python -m pytest -v
```

Six tests passed, covering:

- Synthetic OTLP trace parsing.
- Malformed trace-line counting.
- Client-span downstream service inference.
- Adaptive refresh on structural change.
- Periodic refresh interval counting.
- Cycle-safe reverse-cascade propagation.

## 10. Limitations

- The experiment uses a local Kind cluster rather than a production Kubernetes environment.
- Some telemetry records contain incomplete service names.
- `traceservice` appeared as an instrumentation/export artifact and should not be treated as a business microservice.
- The experimental comparison covers only nine observation windows.
- Risk scores use heuristic weights rather than a trained machine-learning model.
- The cascade simulator is an in-memory what-if analysis and does not inject actual failures.
- Larger-scale validation and more extensive workload testing are required.

## 11. Future Enhancements

- Improve service identity enrichment using Kubernetes metadata.
- Increase the number of observation windows and workload variations.
- Improve operational filtering of instrumentation artifacts.
- Validate cascade analysis using controlled fault-injection experiments.
- Evaluate processing overhead under larger microservice environments.
- Improve receiver security and production readiness.

## 12. Team

**Project:** DynaCascade

**Institution:** KLE Technological University, Hubballi

**Department:** School of Computer Science and Artificial Intelligence Engineering

**Academic Year:** 2026–2027

**Team Members:**
- Chirag Salecha
- Achyuth RH
- Adarsh MR

**Project Guide:** Mr. Dheeraj Kumar

---

## 13. Acknowledgement

We sincerely thank our project guide, Mr. Dheeraj Kumar, and the School of Computer Science and Artificial Intelligence Engineering at KLE Technological University for their guidance and support throughout this project.

---

<p align="center">
  **DynaCascade — Observe. Adapt. Analyze.**
</p>
