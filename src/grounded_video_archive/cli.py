from __future__ import annotations

import argparse
import json
from pathlib import Path

from .archive import ArchiveStore, read_segments


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the versioned archive retrieval evaluation.")
    parser.add_argument("--archive", default="data/archive.json")
    parser.add_argument("--queries", default="data/eval_queries.json")
    args = parser.parse_args()
    store = ArchiveStore()
    try:
        store.load_segments(read_segments(args.archive))
        cases = json.loads(Path(args.queries).read_text(encoding="utf-8"))
        results = []
        for case in cases:
            hits = store.search(case["query"])
            results.append(
                {
                    "query": case["query"],
                    "expected_video_id": case["expected_video_id"],
                    "top_video_id": hits[0].video_id if hits else None,
                    "hit_at_1": (
                        bool(hits and hits[0].video_id == case["expected_video_id"])
                        if case["expected_video_id"] is not None
                        else None
                    ),
                    "abstained": not bool(hits),
                    "correct_decision": (
                        bool(hits and hits[0].video_id == case["expected_video_id"])
                        if case["expected_video_id"] is not None
                        else not bool(hits)
                    ),
                }
            )
        total = len(results)
        print(
            json.dumps(
                {
                    "query_count": total,
                    "in_archive_query_count": sum(item["hit_at_1"] is not None for item in results),
                    "hit_at_1": (
                        sum(item["hit_at_1"] for item in results if item["hit_at_1"] is not None)
                        / sum(item["hit_at_1"] is not None for item in results)
                        if any(item["hit_at_1"] is not None for item in results)
                        else 0
                    ),
                    "correct_decision_rate": (
                        sum(item["correct_decision"] for item in results) / total if total else 0
                    ),
                    "abstention_rate": sum(item["abstained"] for item in results) / total if total else 0,
                    "results": results,
                },
                indent=2,
            )
        )
    finally:
        store.close()


if __name__ == "__main__":
    main()
