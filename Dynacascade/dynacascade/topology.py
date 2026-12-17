"""Adaptive and periodic topology refresh, evaluated on the same windows."""

def drift(kept, seen):
    """0..1 difference between the maintained topology and an observed window."""
    keys = set(kept) | set(seen)
    if not keys:
        return 0.0, {"structure": 0.0, "traffic": 0.0, "errors": 0.0}
    structure = 1 - len(set(kept) & set(seen)) / len(keys)
    total_k = sum(e["calls"] for e in kept.values()) or 1
    total_s = sum(e["calls"] for e in seen.values()) or 1
    traffic = errors = 0.0
    for k in keys:
        a, b = kept.get(k, {}), seen.get(k, {})
        share = b.get("calls", 0) / total_s
        traffic += abs(a.get("calls", 0) / total_k - share) / 2
        errors += abs(a.get("error_rate", 0) - b.get("error_rate", 0)) * share
    parts = {"structure": structure, "traffic": traffic, "errors": min(1.0, errors)}
    score = 0.5 * structure + 0.25 * traffic + 0.25 * parts["errors"]
    return score, parts

def run(wins, policy="adaptive", threshold=0.08, cost=0.5, max_age=10, period=5):
    """Replay windows. Adaptive raises its bar right after a refresh (cost penalty)."""
    kept, age, log = {}, 0, []
    for t, seen in wins:
        age += 1
        score, parts = drift(kept, seen)
        bar = threshold * (1 + cost / age)
        if not log:
            reason = "initial build"
        elif policy == "periodic":
            reason = f"every {period} windows" if age >= period else ""
        elif score >= bar:
            top = max(parts, key=parts.get)
            reason = f"drift {score:.3f} >= {bar:.3f} (largest change: {top})"
        else:
            reason = f"age limit {max_age}" if age >= max_age else ""
        if reason:
            kept, age = seen, 0
        stale = drift(kept, seen)[0]
        union = set(kept) | set(seen)
        missed = 1 - len(set(kept) & set(seen)) / len(union) if union else 0.0
        log.append({"time": t, "drift": score, "refreshed": bool(reason), "reason": reason,
                    "staleness": stale, "edge_mismatch": missed,
                    "edges_processed": len(seen) if reason else 0, "topology": kept})
    return log

def summarize(log):
    n = len(log) or 1
    return {"windows": len(log), "refreshes": sum(r["refreshed"] for r in log),
            "edges_processed": sum(r["edges_processed"] for r in log),
            "mean_staleness": sum(r["staleness"] for r in log) / n,
            "mean_edge_mismatch": sum(r["edge_mismatch"] for r in log) / n}
