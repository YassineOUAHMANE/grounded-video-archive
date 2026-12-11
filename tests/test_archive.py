import json

import pytest
from fastapi.testclient import TestClient

from grounded_video_archive.app import create_app
from grounded_video_archive.archive import ArchiveStore, Segment, format_timestamp, read_segments


def test_search_returns_matching_evidence_and_real_timestamp():
    store = ArchiveStore()
    store.load_segments(
        [
            Segment(
                "clip-1",
                "Map history",
                63,
                89,
                "Surveyor Émile Laurent drew the harbor map.",
                "Close-up of handwritten marginal notes.",
                ("Émile", "Laurent"),
                "Transcript names Émile Laurent as surveyor.",
            )
        ]
    )
    result = store.search("harbor map")[0]
    assert format_timestamp(result.start_seconds) == "00:01:03"
    assert result.end_seconds == 89
    assert result.start_seconds == 63
    assert result.attribution_evidence.startswith("Transcript names")
    store.close()


def test_empty_and_unrelated_queries_abstain():
    store = ArchiveStore()
    store.load_segments(
        [Segment("clip", "River", 1, 5, "Native reeds shelter young fish.", "", (), "")]
    )
    assert store.search("  ") == []
    assert store.search("volcano submarine") == []
    assert store.search("volcano submarine", abstain_below=0.6) == []
    store.close()


def test_search_limits_are_validated_even_for_empty_query():
    store = ArchiveStore()
    with pytest.raises(ValueError, match="limit"):
        store.search("", limit=0)
    store.close()


def test_invalid_time_range_rejected_without_indexing(tmp_path):
    store = ArchiveStore()
    with pytest.raises(ValueError, match="invalid segment time"):
        store.load_segments([Segment("clip", "Title", 9, 3, "Transcript", "", (), "")])
    assert store.search("Transcript") == []
    store.close()


def test_api_serves_ui_health_and_abstention():
    app = create_app(archive_path="data/archive.json")
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        health = client.get("/healthz").json()
        assert health["indexed_segments"] == 8
        result = client.get("/search", params={"query": "harbor map"}).json()
        assert result["status"] == "grounded"
        assert result["results"][0]["timestamp"] in {"00:00:18", "00:01:03"}
        assert result["results"][0]["end_timestamp"] in {"00:00:42", "00:01:29"}
        assert client.get("/search", params={"query": "volcano submarine"}).json()["abstained"]


def test_archive_loader_requires_a_json_array(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"not": "an array"}))
    with pytest.raises(ValueError, match="JSON array"):
        read_segments(path)
