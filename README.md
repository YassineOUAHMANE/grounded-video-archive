# Grounded Video Archive

**Search timestamped video transcripts and inspect the evidence behind each result.**

This runnable archive explorer combines full-text retrieval across transcript, title, and curated frame-description fields with visible timestamped evidence. When the query has no adequate lexical overlap, the API abstains instead of inventing an answer. Catalogue entities are displayed with their supporting annotation, never as unsupported model-generated attribution.

> **Scope:** this demo uses a small synthetic dataset; it does not contain real video, run speech recognition, or perform computer vision. Frame descriptions are supplied annotations. The score is lexical query-term coverage, not a calibrated probability or semantic relevance guarantee.

## Animated walkthrough

![Illustrative animation of searching the synthetic archive for a harbor map, selecting a timestamped segment, and inspecting its transcript and curated frame-note evidence.](docs/archive-search-demo.gif)

This animation illustrates the demo flow using synthetic archive records; it is not footage from a real video collection.

## Preview

![Screenshot of the running Grounded Video Archive search page.](docs/ui-preview.png)

The page above is captured from the running app. Search the demo from the browser to see timestamped matches and their transcript and catalogue evidence.

## Architecture

![Grounded Video Archive flow: validated segment JSON is indexed by SQLite FTS5, searched through FastAPI, and displayed as evidence-backed results or an explicit abstention.](docs/architecture.svg)

## Run locally

Requires Python 3.11+ and SQLite built with FTS5 (included with standard Python builds).

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn grounded_video_archive.app:app --reload
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) and try `harbor map surveyor`, `native reeds riverbank fish`, or `lunar crater telescope`. Search the API directly:

```bash
curl 'http://127.0.0.1:8000/search?query=harbor%20map'
curl 'http://127.0.0.1:8000/healthz'
```

FastAPI's interactive endpoint documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

`make test` runs the API and retrieval tests. `make evaluate` runs the versioned retrieval query set and reports hit@1 and abstention rate. `docker build -t grounded-video-archive . && docker run --rm -p 8000:8000 grounded-video-archive` runs the same demo in a container.

- Every match carries a video ID, original time range, transcript excerpt, and optional frame note.
- The result's `confidence` is the fraction of unique query terms found in the matched metadata/transcript. Tune `abstain_below` to change the coverage threshold; it is intentionally labeled as a lexical coverage score.
- The index is created locally and in memory by default. Set `ARCHIVE_DB` for a file-backed SQLite index and `ARCHIVE_DATA` to select another JSON archive.
- No external model, embedding service, API key, or network request is required.

## Data format

Each JSON record represents one segment:

```json
{
  "video_id": "archive-tour-01",
  "title": "A Short History of the City Archive",
  "start_seconds": 18,
  "end_seconds": 42,
  "transcript": "The archive began cataloguing paper maps...",
  "frame_caption": "Curator stands beside a wall-sized map.",
  "entities": ["Lina Moreau"],
  "attribution_evidence": "Transcript identifies Lina Moreau as the curator."
}
```

The sample records are invented for this demo. For real deployments, include only media and annotations you have rights to use, retain source/time provenance, and obtain human-reviewed labels before publishing accuracy claims.

## Evaluation

The checked-in evaluation set has four in-archive queries and one deliberately out-of-corpus query. Its current smoke-test score is 4/4 hit@1 on the in-archive queries and 5/5 correct decisions including the negative query, with 1/5 abstentions. The script reports hit@1, correct-decision rate, and abstention rate. This fixed set is **not** a statistically representative retrieval benchmark. Add held-out queries, manually annotate relevant timestamp ranges, compare with a baseline, and report confidence intervals before making general performance claims.

## Research context

The design is motivated by recent evidence-centered RAG and multimodal attribution research:

- [DM-Lab at TREC 2026 RAG: Multi-Query Retrieval, Ensemble Judging, and Claim-Pack Generation](https://arxiv.org/abs/2611.28233) (submitted 20 November 2026)
- [Catalogue-Grounded Multimodal Attribution for Museum Video under Resource and Regulatory Constraints](https://arxiv.org/abs/2603.11147) (submitted 11 March 2026)

The papers are preprints; their results do not validate this demo or imply that a small dataset generalizes to other archives.

## License

MIT. See [LICENSE](LICENSE).
