from evaluation.local_documents import evaluate_documents


def test_local_document_scorecard_is_repeatable_and_keeps_misses_visible(tmp_path):
    first, repeat = (tmp_path / name for name in ("first", "repeat"))
    first.mkdir()
    repeat.mkdir()
    report = evaluate_documents(first)
    assert report == evaluate_documents(repeat)

    cases = {case["id"]: case for case in report["cases"]}
    same_name = cases["same-name"]
    assert same_name["hits_at_k"] == 1
    assert same_name["wrong_person"] == same_name["unexpected"] == ["Facilities"]
    assert cases["reviewed-name"]["selected"] == ["Hardware"]
    assert cases["reviewed-name"]["wrong_person"] == []
    assert cases["mixed-script"]["selected"] == ["Mixed"]
    assert cases["synonym-gap"]["missing_at_k"] == ["Hardware"]
    assert cases["synonym-gap"]["blocked"]
    assert not cases["unimported-line"]["selected"]
    assert cases["unimported-line"]["blocked"]
    assert all(
        not case["trace_errors"] and not case["out_of_pack"] for case in cases.values()
    )


def test_document_provenance_and_source_boundary_are_reported_separately(tmp_path):
    report = evaluate_documents(tmp_path)
    assert report["provenance"] == {
        "capture_matches": True,
        "locator_matches": True,
        "quote_matches": True,
        "unimported_line_absent": True,
    }
    assert report["foreign_pack"] == report["foreign_project"] == [404, "pack_missing"]
    assert report["revoked_quote"] == [409, "source_unavailable"]
    assert report["saved_statement_after_revocation"] == ["Mixed"]
    assert report["pack_capture_and_request_state_preserved"]
    assert report["original_files_preserved"]
