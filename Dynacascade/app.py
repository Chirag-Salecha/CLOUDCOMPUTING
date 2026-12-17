import csv, io
from datetime import datetime, timezone
from pathlib import Path
import networkx as nx
import plotly.graph_objects as go
import streamlit as st
from dynacascade import risk, topology, traces

ROOT = Path(__file__).parent
st.set_page_config(page_title="DynaCascade", layout="wide")
st.title("DynaCascade")
st.caption("Cost-aware topology adaptation for cascading failure prediction")

def csv_text(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()

with st.sidebar:
    source = st.radio("Trace source", ["Simulated sample", "Live file", "Upload"])
    if source == "Upload":
        up = st.file_uploader("OTLP JSON or JSONL", type=["json", "jsonl"])
        text = up.getvalue().decode("utf-8", "replace") if up else ""
    else:
        name = "sample_simulated_traces.jsonl" if source == "Simulated sample" else "live_traces.jsonl"
        f = ROOT / "data" / name
        text = f.read_text(encoding="utf-8", errors="replace") if f.exists() else ""
    st.button("Reload data")
    seconds = st.slider("Window (seconds)", 10, 300, 60, 10)
    threshold = st.slider("Drift threshold", 0.01, 0.50, 0.08, 0.01)
    cost = st.slider("Refresh cost penalty", 0.0, 3.0, 0.5, 0.1)
    max_age = st.slider("Maximum age (windows)", 2, 30, 10)
    period = st.slider("Periodic baseline interval (windows)", 1, 30, 5)

spans, skipped = traces.parse_otlp(text) if text.strip() else ([], 0)
wins = traces.windows(traces.calls_from_spans(spans), seconds)
if not wins:
    st.info("No cross-service calls found. Start the receiver, generate traffic in Online "
            "Boutique, then reload, or choose the simulated sample.")
    st.stop()
if skipped:
    st.warning(f"Skipped {skipped} unreadable line(s).")
sim = sum(s["simulated"] for s in spans)
label = "SIMULATED" if sim == len(spans) else "MIXED" if sim else "observed"
if sim:
    st.error(f"{label} DATA: {sim} of {len(spans)} spans are synthetic, not real telemetry.")

log = topology.run(wins, "adaptive", threshold, cost, max_age)
base = topology.run(wins, "periodic", period=period)
graph_tab, risk_tab, exp_tab = st.tabs(["Dependency graph", "Risk and simulation", "Experiment"])
edges = log[-1]["topology"]
g = risk.build_graph(edges)

with risk_tab:
    st.caption("Heuristic scores for comparing services, not calibrated failure probabilities. "
               "Simulation runs in memory and never touches your cluster.")
    ranking = risk.rank(g)
    st.dataframe(ranking, use_container_width=True)
    failed = st.selectbox("Simulate failure of", [r["service"] for r in ranking])
    impact, cause = risk.simulate(g, failed)
    hit = [{"service": n, "impact_score": round(v, 3),
            "why": " depends on ".join(risk.path(cause, n, failed))}
           for n, v in sorted(impact.items(), key=lambda x: -x[1]) if v and n != failed]
    if hit:
        st.dataframe(hit, use_container_width=True)
    else:
        st.write("No observed callers depend on this service.")

with graph_tab:
    pos = nx.spring_layout(g, seed=7, k=1.5)
    fig = go.Figure()
    for u, v, d in g.edges(data=True):
        color = "#c2410c" if d["error_rate"] > 0.05 else "#94a3b8"
        fig.add_annotation(x=pos[v][0], y=pos[v][1], ax=pos[u][0], ay=pos[u][1],
                           xref="x", yref="y", axref="x", ayref="y", text="",
                           arrowhead=3, arrowcolor=color, standoff=14)
        mid = (pos[u] + pos[v]) / 2
        fig.add_scatter(x=[mid[0]], y=[mid[1]], mode="markers", marker={"size": 7, "color": color},
                        hovertext=f"{u} calls {v}<br>{d['calls']} calls, {d['error_rate']:.1%} errors, "
                                  f"{d['ms']:.1f} ms, {d['inferred']} inferred", hoverinfo="text")
    fig.add_scatter(x=[pos[n][0] for n in g], y=[pos[n][1] for n in g], mode="markers+text",
                    text=list(g), textposition="top center", hoverinfo="text",
                    marker={"size": 24, "color": [impact[n] for n in g], "cmin": 0, "cmax": 1,
                            "colorscale": [[0, "#0f766e"], [1, "#dc2626"]], "showscale": True,
                            "colorbar": {"title": "Simulated impact"}})
    fig.update_layout(height=620, showlegend=False, xaxis_visible=False, yaxis_visible=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Maintained topology ({label} data). Red edges exceed 5% errors. Node color shows "
               f"the what-if failure of {failed}, chosen on the Risk tab.")

with exp_tab:
    a, b = topology.summarize(log), topology.summarize(base)
    st.dataframe([{"policy": "adaptive", "data": label, **a},
                  {"policy": "periodic", "data": label, **b}], use_container_width=True)
    times = [datetime.fromtimestamp(r["time"], timezone.utc) for r in log]
    fig = go.Figure()
    for title, run in (("Adaptive", log), ("Periodic", base)):
        fig.add_scatter(x=times, y=[r["staleness"] for r in run], name=f"{title} staleness")
        fig.add_scatter(x=[t for t, r in zip(times, run) if r["refreshed"]],
                        y=[r["staleness"] for r in run if r["refreshed"]],
                        mode="markers", name=f"{title} refresh")
    st.plotly_chart(fig, use_container_width=True)
    sweep = [topology.summarize(topology.run(wins, "periodic", period=p)) for p in range(1, 31)]
    fig = go.Figure()
    fig.add_scatter(x=[s["refreshes"] for s in sweep], y=[s["mean_staleness"] for s in sweep],
                    mode="markers", name="Periodic, intervals 1-30")
    fig.add_scatter(x=[a["refreshes"]], y=[a["mean_staleness"]], mode="markers",
                    name="Adaptive", marker={"size": 16, "symbol": "star"})
    fig.update_layout(xaxis_title="Refreshes (cost)", yaxis_title="Mean staleness")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Lower and further left is better. Compare at similar refresh counts. Staleness is "
               "measured against observed traces, not verified ground truth.")
    rows = [{"data": label, "policy": p, **{k: v for k, v in r.items() if k != "topology"}}
            for p, run in (("adaptive", log), ("periodic", base)) for r in run]
    st.download_button("Download results CSV", csv_text(rows), f"experiment_{label}.csv")
    st.dataframe([r for r in rows if r["refreshed"]], use_container_width=True)
