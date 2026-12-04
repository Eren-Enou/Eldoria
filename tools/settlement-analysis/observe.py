"""Headless analysis, individual/relationship queries and immutable history pages."""
import argparse
import gzip
import json
from pathlib import Path
import time

from campaign import canonical, sha, write_new, budget, invoke
from analysis import reconstruct, load_gzip
import history_index as index


def analyze(evidence, output, indices):
    receipt = json.loads((evidence / "receipt.json").read_bytes())
    assert receipt["source_unchanged"]
    output.mkdir(); indices.mkdir()
    summary, files = [], {}
    for world in receipt["worlds"]:
        cid = world["config"]["id"]
        for label, entry in world["checkpoints"].items():
            data = (evidence / entry["file"]).read_bytes()
            assert sha(data) == entry["gzip_sha256"] and sha(gzip.decompress(data)) == entry["raw_sha256"]
        first = load_gzip(evidence / (cid + "-initial.json.gz"))
        final = load_gzip(evidence / (cid + "-final.json.gz"))
        started = time.perf_counter()
        result = reconstruct(first, final)
        independent_seconds = time.perf_counter() - started
        raw = canonical(result)
        assert canonical(reconstruct(first, final)) == raw, "nonrepeatable analysis"
        destination = output / (cid + "-analysis.json.gz")
        with destination.open("xb") as f:
            with gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as z:
                z.write(raw)
        database = indices / (cid + ".sqlite")
        started = time.perf_counter()
        index.build(final, database)
        index_seconds = time.perf_counter() - started
        started = time.perf_counter()
        verified = index.verify(final, database)
        verify_seconds = time.perf_counter() - started
        page_times = []
        for _ in range(5):
            started = time.perf_counter()
            page = index.page(database, limit=30)
            page_times.append(time.perf_counter() - started)
        assert [r["record"] for r in page["rows"]] == final["payload"]["state"]["history"][:30]
        files[destination.name] = {"raw_sha256": sha(raw), "gzip_sha256": sha(destination.read_bytes()), "gzip_bytes": destination.stat().st_size}
        history = final["payload"]["state"]["history"]
        live = {"state": {k: v for k, v in final["payload"]["state"].items() if k != "history"}, "characters": final["payload"]["characters"]}
        metrics = {"id": cid, "config": world["config"], "records": len(history), "first": result["first"],
                   "food_balance": result["food_balance"], "memory_evictions": result["memory_evictions"],
                   "score_links": result["score_links"], "score_links_after_episode_eviction": result["score_links_after_episode_eviction"],
                   "checkpoint_bytes": world["checkpoints"]["final"]["raw_bytes"],
                   "serialized_history_bytes": len(canonical(history)), "serialized_live_payload_bytes": len(canonical(live)),
                   "index_bytes": database.stat().st_size, "index_sha256": sha(database.read_bytes()),
                   "independent_seconds": independent_seconds, "index_seconds": index_seconds,
                   "index_verify_seconds": verify_seconds, "page30_seconds": page_times,
                   "canonical_verification": verified, "analysis_repeated_exact": True}
        summary.append(metrics)
        print(cid, "analysis/index PASS", metrics["checkpoint_bytes"], metrics["index_bytes"], flush=True)
        budget(indices.parent, 4 * 1024**3)
        # Release the preceding decoded world before loading the next one.
        del first, final, result, raw, history, live, page
    write_new(output / "receipt.json", {"schema": "settlement-v2-analysis-receipt/v1", "worlds": summary, "files": files, "input_receipt_sha256": sha((evidence / "receipt.json").read_bytes()), "scope": "derived observer artifacts, not saves/cognition; timing outside deterministic analyses"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("evidence", type=Path); a.add_argument("--output", type=Path, required=True); a.add_argument("--indices", type=Path, required=True)
    p = sub.add_parser("page")
    p.add_argument("index", type=Path); p.add_argument("--after", type=int, default=-1); p.add_argument("--limit", type=int, default=30); p.add_argument("--actor", type=int); p.add_argument("--cause", type=int)
    q = sub.add_parser("verify-index")
    q.add_argument("checkpoint", type=Path); q.add_argument("index", type=Path)
    for name in ("life", "relationships", "constraints", "windows"):
        p = sub.add_parser(name); p.add_argument("analysis", type=Path)
        if name in ("life", "relationships"):
            p.add_argument("--actor", type=int, required=True)
    a = parser.parse_args()
    if a.command == "analyze":
        analyze(a.evidence, a.output, a.indices)
    elif a.command == "page":
        print(json.dumps(index.page(a.index, a.after, a.limit, a.actor, a.cause), indent=2))
    elif a.command == "verify-index":
        print(json.dumps(index.verify(load_gzip(a.checkpoint), a.index), indent=2))
    else:
        result = json.loads(gzip.decompress(a.analysis.read_bytes()))
        selected = result["individuals"][str(a.actor)] if a.command == "life" else [r for r in result["directed_relationships"] if r["from"] == a.actor or r["to"] == a.actor] if a.command == "relationships" else result[a.command]
        print(json.dumps({"perspective": "read-only observer reconstruction; events reference recorded local inputs, not restored memory", "result": selected}, indent=2))
