from pathlib import Path
from dynacascade import risk, topology, traces

SAMPLE = Path(__file__).parents[1] / "data" / "sample_simulated_traces.jsonl"

def edge(calls=10, errors=0):
    return {"calls": calls, "errors": errors, "error_rate": errors / calls, "ms": 5.0, "inferred": 0}

def test_sample_is_labelled_and_parsed():
    spans, skipped = traces.parse_otlp(SAMPLE.read_text())
    assert skipped == 0 and all(s["simulated"] for s in spans)
    wins = traces.windows(traces.calls_from_spans(spans))
    assert len(wins) == 40 and ("frontend", "cartservice") in wins[0][1]

def test_bad_line_is_counted():
    assert traces.parse_otlp('{"resourceSpans":[]}\nnot json')[1] == 1

def test_uninstrumented_callee_is_inferred():
    span = {"trace": "t", "id": "1", "parent": None, "service": "frontend", "kind": 3,
            "start": 0, "ms": 1, "error": False, "peer": None, "rpc": "hipstershop.AdService"}
    call = traces.calls_from_spans([span])[0]
    assert call["dst"] == "adservice" and call["inferred"]

def test_adaptive_refreshes_only_on_change():
    a = {("a", "b"): edge()}
    b = {("a", "c"): edge()}
    log = topology.run(list(enumerate([a, a, a, b])), max_age=99)
    assert [r["refreshed"] for r in log] == [True, False, False, True]

def test_periodic_interval():
    wins = list(enumerate([{("a", "b"): edge()}] * 6))
    assert topology.summarize(topology.run(wins, "periodic", period=3))["refreshes"] == 2

def test_cascade_goes_to_callers_and_handles_cycles():
    g = risk.build_graph({("a", "b"): edge(), ("b", "c"): edge(), ("c", "a"): edge(),
                          ("c", "d"): edge()})
    impact, cause = risk.simulate(g, "b")
    assert impact["a"] > 0 and impact["d"] == 0
    assert all(0 <= v <= 1 for v in impact.values())
    assert risk.path(cause, "a", "b") == ["a", "b"]
