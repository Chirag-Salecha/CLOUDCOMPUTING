"""Write deterministic SIMULATED traces in OTLP JSON. Not real telemetry."""
import json, random
from pathlib import Path

rng = random.Random(42)
lines = []
for minute in range(40):
    for n in range(20):
        trace = f"{minute:016x}{n:016x}"
        t = (1_767_225_600 + minute * 60 + n * 2) * 10**9
        edges = [("frontend", "productcatalogservice"), ("frontend", "currencyservice"),
                 ("frontend", "cartservice"), ("frontend", "checkoutservice"),
                 ("checkoutservice", "paymentservice"), ("checkoutservice", "cartservice"),
                 ("checkoutservice", "emailservice"), ("cartservice", "redis-cart")]
        if 15 <= minute < 30:  # simulated topology change
            edges += [("frontend", "recommendationservice"),
                      ("recommendationservice", "productcatalogservice")]
        spans = [("frontend", "root", None, False)]
        ids = {"frontend": "root"}
        for i, (src, dst) in enumerate(edges):
            if src not in ids:
                continue
            bad = dst == "paymentservice" and 25 <= minute < 33 and rng.random() < 0.4
            ids.setdefault(dst, f"s{i}")
            spans.append((dst, f"s{i}", ids[src], bad))
        for service, sid, parent, bad in spans:
            span = {"traceId": trace, "spanId": sid, "kind": 2, "startTimeUnixNano": str(t),
                    "endTimeUnixNano": str(t + rng.randint(2, 40) * 10**6),
                    "status": {"code": 2 if bad else 0}}
            if parent:
                span["parentSpanId"] = parent
            res = [{"key": "service.name", "value": {"stringValue": service}},
                   {"key": "dynacascade.simulated", "value": {"boolValue": True}}]
            lines.append(json.dumps({"resourceSpans": [{"resource": {"attributes": res},
                         "scopeSpans": [{"spans": [span]}]}]}, separators=(",", ":")))
out = Path(__file__).resolve().parents[1] / "data" / "sample_simulated_traces.jsonl"
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
