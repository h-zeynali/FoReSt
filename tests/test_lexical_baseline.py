from evaluation.lexical_baseline import evaluate_lexical


def test_baseline_preserves_ranked_evidence_and_expected_gaps(tmp_path):
    first, repeat = (tmp_path / name for name in ("first", "repeat"))
    first.mkdir()
    repeat.mkdir()
    report = evaluate_lexical(first)
    assert report == evaluate_lexical(repeat)

    sources = {case["id"]: case for case in report["sources"]["cases"]}
    packs = {case["id"]: case for case in report["context_pack"]["cases"]}
    assert sources.keys() == packs.keys()
    for path in (sources, packs):
        for case in path.values():
            assert not case["trace_errors"]
        for key in (
            "english-synonym",
            "persian-paraphrase",
            "persian-to-english",
            "english-to-persian",
        ):
            assert path[key]["missing_at_k"] == path[key]["expected"]
            assert path[key]["selected"] == []
        assert path["no-evidence"]["selected"] == []
        assert path["same-name"]["wrong_person"] == ["facilities.md"]
        assert path["same-name"]["first_relevant_rank"] == 2

    assert sources["exact-speed"]["results"] == [{"path": "crc-10g.txt", "line": 2}]
    assert packs["exact-speed"]["selected"][0] == "crc-10g.txt"
    assert "crc-1g.txt" in packs["exact-speed"]["unexpected"]
    assert packs["exact-speed"]["results"][0]["version"] == 1
    assert packs["exact-speed"]["results"][0]["revision"] > 0
    assert all(not case["out_of_pack"] for case in packs.values())
    assert all(
        case["coverage"] == {"checked": 11, "skipped": 0, "limited": False}
        for case in sources.values()
    )
    assert sources["source-only"]["selected"] == ["raw-only.txt"]
    assert packs["source-only"]["expected"] == packs["source-only"]["selected"] == []


def test_baseline_reports_access_checks_and_preserves_state(tmp_path):
    report = evaluate_lexical(tmp_path)
    again = {"status": 409, "detail": "review_again"}
    assert report["sources"]["access_checks"] == {
        "unapproved": again,
        "stale_scan": again,
        "unlisted_file": {"status": 404, "detail": "file_missing"},
        "changed_file": {"checked": 1, "skipped": 1, "matches": []},
        "disabled": again,
    }
    assert report["context_pack"]["access_checks"] == {
        "foreign_project": {"status": 404, "detail": "pack_missing"},
    }
    assert report["captures_pack_and_requests_preserved"]
    assert report["original_files_preserved"]
