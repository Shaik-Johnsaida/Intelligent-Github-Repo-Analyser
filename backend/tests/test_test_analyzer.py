from app.static_analysis.test_analyzer import TestAnalyzer


def test_test_analyzer_maps_tests_to_source_files(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "service.py").write_text("def run():\n    return 1\n", encoding="utf-8")
    (tmp_path / "orphan.py").write_text("def orphan():\n    return 2\n", encoding="utf-8")
    (tmp_path / "tests" / "test_service.py").write_text("import pytest\ndef test_run():\n    assert True\n", encoding="utf-8")

    files_list = [
        {"path": "service.py", "loc": 2},
        {"path": "orphan.py", "loc": 2},
        {"path": "tests/test_service.py", "loc": 3},
    ]
    res = TestAnalyzer.analyze(str(tmp_path), files_list)

    assert res["has_tests"] is True
    assert "pytest" in res["frameworks"]
    assert "service.py" in res["protected_sources"]
    assert "orphan.py" in res["unprotected_sources_sample"]
    assert res["protection_ratio"] == 50.0
