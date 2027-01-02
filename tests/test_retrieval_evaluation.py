from evaluation.retrieval import FPGA, Case, evaluate, score


def test_known_evidence_scorecard(tmp_path):
    report = evaluate(tmp_path / "first.sqlite3")
    assert report == evaluate(tmp_path / "repeat.sqlite3")
    cases = {case["id"]: case for case in report["cases"]}
    assert set(cases["fpga-resume"]["selected"]) == set(FPGA)
    for label, expected in {
        "fpga-measurement": ["H2"],
        "fpga-simulator": ["H4"],
        "fpga-protocol": ["H5"],
        "mixed-script": ["Mixed"],
        "missing-evidence": [],
    }.items():
        assert cases[label]["selected"] == expected
        assert cases[label]["blocked"] == (not expected)
    assert all(
        not case["trace_errors"] and not case["out_of_pack"] for case in cases.values()
    )
    assert report["other_project_status"] == 404
    assert report["preview_preserved_state"]


def test_same_name_gap_is_visible_even_when_relevant_evidence_is_found(tmp_path):
    report = evaluate(tmp_path / "same_name.sqlite3")
    assert report["directory"] == {
        "candidates": ["Facilities", "Hardware"],
        "confirmed": [],
    }
    cases = {case["id"]: case for case in report["cases"]}
    bare, qualified, reviewed = (
        cases[key] for key in ("same-name", "qualified-name", "reviewed-name")
    )
    assert bare["first_relevant_rank"] == 2
    assert qualified["first_relevant_rank"] == 1
    for case in (bare, qualified):
        assert case["hits_at_k"] == 1
        assert case["missing_at_k"] == []
        assert case["unexpected"] == case["wrong_person"] == ["Facilities"]
    assert reviewed["selected"] == ["Hardware"]
    assert reviewed["wrong_person"] == []
    assert cases["linked-name"]["selected"] == ["Hardware"]
    assert cases["linked-name"]["wrong_person"] == []
    assert cases["linked-topic"]["selected"] == ["Mixed"]


def test_score_detects_missing_top_results_without_hiding_later_matches():
    case = Case(
        "ranking", "example", "name", ("target", "unseen"), ("different person",)
    )
    result = score(case, ["different person", "other", "irrelevant", "target"])
    assert result["k"] == 3 and result["hits_at_k"] == 0
    assert result["first_relevant_rank"] == 4
    assert result["missing_at_k"] == ["target", "unseen"]
    assert result["wrong_person"] == ["different person"]
    assert result["unexpected"] == ["different person", "other", "irrelevant"]
