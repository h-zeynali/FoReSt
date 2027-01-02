from contextlib import closing
from sqlite3 import connect

from fastapi.testclient import TestClient

from evaluation.lexical_baseline import DOCUMENTS, seed_sources
from evaluation.semantic_baseline import Vectors, file_passages, rank
from forest import create_app


class FakeEncoder:
    fingerprints = ("synthetic",)

    def encode(self, role, text):
        return [0.0, 1.0] if text == "other" else [1.0, 0.0]


def test_rank_reuses_only_current_passage_vectors(tmp_path):
    a = ("a", "match", {"line": 2, "digest": "one"})
    b = ("b", "other", {"line": 2, "digest": "two"})
    path = tmp_path / "cache.sqlite3"
    with closing(connect(path)) as db:
        db.execute(
            "CREATE TABLE forest_e5_vectors(key TEXT PRIMARY KEY, vector TEXT NOT NULL)"
        )
        vectors = Vectors(FakeEncoder(), db)
        expected = rank(vectors, "sources", [b, a], "request")
        assert [row["label"] for row in expected] == ["a", "b"]
        assert vectors.hits == 0 and vectors.misses == 2

    with closing(connect(path)) as db:
        vectors = Vectors(FakeEncoder(), db)
        assert rank(vectors, "sources", [a, b], "request") == expected
        assert vectors.hits == 2 and vectors.misses == 0
        changed = ("a", "other", {"line": 2, "digest": "three"})
        assert rank(vectors, "sources", [changed, b], "request")[0]["similarity"] == 0
        assert vectors.misses == 1
        assert rank(vectors, "sources", [], "request") == []


def test_source_candidates_are_explicit_and_versioned(tmp_path):
    with TestClient(
        create_app(tmp_path / "data.sqlite3"),
        base_url="http://127.0.0.1",
        headers={"X-Forest": "1"},
    ) as api:
        folder = tmp_path / "notes"
        url, source, _ = seed_sources(api, folder)
        chosen, extra = tuple(DOCUMENTS)[:2]
        assert [row[0] for row in file_passages(api, url, source, (chosen,))] == [
            chosen
        ]
        assert extra in source["files"]
        (folder / chosen).write_text("Changed", encoding="utf-8")
        assert not list(file_passages(api, url, source, (chosen,)))
