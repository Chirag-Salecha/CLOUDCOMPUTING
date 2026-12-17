"""Turn OTLP/JSON trace data into time-windowed service dependency edges."""
import json

SIM_FLAG = "dynacascade.simulated"

def _attrs(items):
    return {a["key"]: next(iter(a.get("value", {}).values()), None) for a in items or []}

def parse_otlp(text):
    """Accept one OTLP JSON object or JSON lines. Returns (spans, skipped_lines)."""
    try:
        docs, skipped = [json.loads(text)], 0
    except json.JSONDecodeError:
        docs, skipped = [], 0
        for line in text.splitlines():
            if not line.strip():
                continue
            try:
                docs.append(json.loads(line))
            except json.JSONDecodeError:
                skipped += 1
    spans = {}
    for doc in docs:
        for rs in doc.get("resourceSpans", []):
            res = _attrs(rs.get("resource", {}).get("attributes"))
            service = res.get("service.name") or ""
            if not service or service.startswith("unknown_service"):
                service = res.get("k8s.deployment.name") or service or "unknown"
            for scope in rs.get("scopeSpans", []):
                for s in scope.get("spans", []):
                    a = _attrs(s.get("attributes"))
                    start = int(s.get("startTimeUnixNano", 0))
                    key = (s.get("traceId"), s.get("spanId"))
                    spans[key] = {
                        "trace": key[0], "id": key[1], "parent": s.get("parentSpanId"),
                        "service": service, "kind": s.get("kind"), "start": start / 1e9,
                        "ms": max(0, int(s.get("endTimeUnixNano", start)) - start) / 1e6,
                        "error": s.get("status", {}).get("code") in (2, "STATUS_CODE_ERROR"),
                        "peer": a.get("peer.service"), "rpc": a.get("rpc.service"),
                        "simulated": str(res.get(SIM_FLAG, "")).lower() == "true",
                    }
    return list(spans.values()), skipped

def calls_from_spans(spans):
    """One record per cross-service call (caller depends on callee)."""
    index = {(s["trace"], s["id"]): s for s in spans}
    calls, answered = [], set()
    for s in spans:
        parent = index.get((s["trace"], s["parent"]))
        if parent and parent["service"] != s["service"]:
            answered.add((parent["trace"], parent["id"]))
            calls.append({"src": parent["service"], "dst": s["service"], "start": s["start"],
                          "ms": s["ms"], "error": s["error"] or parent["error"], "inferred": False})
    # Uninstrumented callees: infer from client spans that have no child service span.
    for s in spans:
        if s["kind"] not in (3, "SPAN_KIND_CLIENT") or (s["trace"], s["id"]) in answered:
            continue
        dst = s["peer"] or (s["rpc"] or "").split(".")[-1].lower()
        if dst and dst != s["service"]:
            calls.append({"src": s["service"], "dst": dst, "start": s["start"],
                          "ms": s["ms"], "error": s["error"], "inferred": True})
    return calls

def windows(calls, seconds=60):
    """Non-empty windows as [(start_time, {(src, dst): stats})], oldest first."""
    buckets = {}
    for c in calls:
        start = int(c["start"] // seconds * seconds)
        e = buckets.setdefault(start, {}).setdefault(
            (c["src"], c["dst"]), {"calls": 0, "errors": 0, "ms": 0.0, "inferred": 0})
        e["calls"] += 1
        e["errors"] += c["error"]
        e["ms"] += c["ms"]
        e["inferred"] += c["inferred"]
    for edges in buckets.values():
        for e in edges.values():
            e["ms"] /= e["calls"]
            e["error_rate"] = e["errors"] / e["calls"]
    return sorted(buckets.items())
