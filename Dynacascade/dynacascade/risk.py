"""Explainable heuristic cascade risk. Scores are NOT calibrated probabilities."""
import networkx as nx

def build_graph(edges):
    g = nx.DiGraph()
    for (src, dst), stats in edges.items():
        g.add_edge(src, dst, **stats)
    for u in g:
        total = sum(d["calls"] for _, _, d in g.out_edges(u, data=True))
        for _, _, d in g.out_edges(u, data=True):
            d["share"] = d["calls"] / total
    return g

def simulate(g, failed, attenuation=0.8):
    """In-memory what-if only. Failure spreads from callee back to its callers."""
    impact = {n: 0.0 for n in g}
    cause = {}
    if failed not in g:
        return impact, cause
    impact[failed] = 1.0
    for _ in range(len(g)):
        changed = False
        for u in g:
            if u == failed:
                continue
            ok, best = 1.0, (0.0, None)
            for _, v, d in g.out_edges(u, data=True):
                p = min(1.0, attenuation * (0.5 + 0.5 * d["share"]) + d["error_rate"])
                c = p * impact[v]
                ok *= 1 - c
                if c > best[0]:
                    best = (c, v)
            if 1 - ok > impact[u] + 1e-6:
                impact[u], cause[u], changed = 1 - ok, best[1], True
        if not changed:
            break
    return impact, cause

def path(cause, node, failed):
    """Strongest dependency chain from an affected service to the failed one."""
    out = [node]
    while out[-1] != failed and cause.get(out[-1]) and cause[out[-1]] not in out:
        out.append(cause[out[-1]])
    return out

def rank(g):
    """Per service: 50% blast radius, 30% observed incoming errors, 20% latency."""
    raw = {}
    for n in g:
        inc = [d for _, _, d in g.in_edges(n, data=True)]
        calls = sum(d["calls"] for d in inc) or 1
        impact, _ = simulate(g, n)
        raw[n] = ((sum(impact.values()) - 1) / max(1, len(g) - 1),
                  sum(d["errors"] for d in inc) / calls,
                  sum(d["ms"] * d["calls"] for d in inc) / calls)
    slowest = max((v[2] for v in raw.values()), default=0) or 1
    rows = [{"service": n, "risk": 0.5 * b + 0.3 * e + 0.2 * ms / slowest,
             "blast_radius": b, "error_rate": e, "latency_ms": ms}
            for n, (b, e, ms) in raw.items()]
    return sorted(rows, key=lambda r: -r["risk"])
