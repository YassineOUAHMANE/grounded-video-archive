from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


@dataclass(frozen=True)
class Segment:
    video_id: str
    title: str
    start_seconds: float
    end_seconds: float
    transcript: str
    frame_caption: str
    entities: tuple[str, ...]
    attribution_evidence: str


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    title: str
    start_seconds: float
    end_seconds: float
    transcript: str
    frame_caption: str
    entities: tuple[str, ...]
    attribution_evidence: str
    confidence: float

    def to_dict(self) -> dict:
        return {
            "video_id": self.video_id,
            "title": self.title,
            "start_seconds": self.start_seconds,
            "end_seconds": self.end_seconds,
            "timestamp": format_timestamp(self.start_seconds),
            "end_timestamp": format_timestamp(self.end_seconds),
            "transcript": self.transcript,
            "frame_caption": self.frame_caption,
            "entities": list(self.entities),
            "attribution_evidence": self.attribution_evidence,
            "confidence": round(self.confidence, 3),
        }


def tokenize(text: str) -> list[str]:
    return [token.casefold() for token in TOKEN_RE.findall(text) if len(token) > 1]


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, remainder = divmod(total, 3600)
    minutes, seconds_part = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds_part:02d}"


class ArchiveStore:
    def __init__(self, database: str | Path = ":memory:"):
        self.connection = sqlite3.connect(str(database), check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        try:
            self.connection.execute(
                """CREATE VIRTUAL TABLE IF NOT EXISTS segment_index USING fts5(
                    video_id UNINDEXED, title, start_seconds UNINDEXED, end_seconds UNINDEXED,
                    transcript, frame_caption, entities, attribution_evidence
                )"""
            )
        except sqlite3.OperationalError as error:
            self.connection.close()
            raise RuntimeError("This SQLite build must include FTS5 support") from error

    def close(self) -> None:
        self.connection.close()

    def load_segments(self, segments: Iterable[Segment]) -> int:
        prepared = []
        for segment in segments:
            if not segment.video_id or not segment.title or not segment.transcript:
                raise ValueError("video_id, title, and transcript are required")
            if segment.start_seconds < 0 or segment.end_seconds <= segment.start_seconds:
                raise ValueError(f"invalid segment time range for {segment.video_id}")
            prepared.append(segment)
        self.connection.execute("DELETE FROM segment_index")
        self.connection.executemany(
            """INSERT INTO segment_index
               (video_id, title, start_seconds, end_seconds, transcript, frame_caption, entities, attribution_evidence)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            [
                (
                    segment.video_id,
                    segment.title,
                    segment.start_seconds,
                    segment.end_seconds,
                    segment.transcript,
                    segment.frame_caption,
                    " ".join(segment.entities),
                    segment.attribution_evidence,
                )
                for segment in prepared
            ],
        )
        self.connection.commit()
        return len(prepared)

    def search(self, query: str, limit: int = 5, abstain_below: float = 0.25) -> list[SearchResult]:
        if not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50")
        if not 0 <= abstain_below <= 1:
            raise ValueError("abstain_below must be between 0 and 1")
        terms = list(dict.fromkeys(tokenize(query)))
        if not terms:
            return []
        match_expression = " OR ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms)
        rows = self.connection.execute(
            """SELECT video_id, title, start_seconds, end_seconds, transcript, frame_caption, entities,
                      attribution_evidence, bm25(segment_index) AS rank
               FROM segment_index
               WHERE segment_index MATCH ?
               ORDER BY rank
               LIMIT ?""",
            (match_expression, limit),
        ).fetchall()
        results = []
        query_terms = set(terms)
        for row in rows:
            indexed_text = " ".join(
                (row["title"], row["transcript"], row["frame_caption"], row["entities"])
            )
            matching_terms = query_terms.intersection(tokenize(indexed_text))
            confidence = len(matching_terms) / len(query_terms)
            if confidence < abstain_below:
                continue
            results.append(
                SearchResult(
                    video_id=row["video_id"],
                    title=row["title"],
                    start_seconds=float(row["start_seconds"]),
                    end_seconds=float(row["end_seconds"]),
                    transcript=row["transcript"],
                    frame_caption=row["frame_caption"],
                    entities=tuple(filter(None, row["entities"].split())),
                    attribution_evidence=row["attribution_evidence"],
                    confidence=confidence,
                )
            )
        return results


def read_segments(path: str | Path) -> list[Segment]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("archive file must contain a JSON array")
    segments = []
    for row in raw:
        segments.append(
            Segment(
                video_id=row["video_id"],
                title=row["title"],
                start_seconds=float(row["start_seconds"]),
                end_seconds=float(row["end_seconds"]),
                transcript=row["transcript"],
                frame_caption=row.get("frame_caption", ""),
                entities=tuple(row.get("entities", [])),
                attribution_evidence=row.get("attribution_evidence", ""),
            )
        )
    return segments
