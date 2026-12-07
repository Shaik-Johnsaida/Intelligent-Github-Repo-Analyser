from app.static_analysis.language_detector import LanguageDetector


def test_language_detector_classifies_source_vs_non_source(tmp_path):
    (tmp_path / "app.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Doc\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "ignored.js").write_text("console.log(1);\n", encoding="utf-8")

    res = LanguageDetector.analyze(str(tmp_path))
    paths = {f["path"] for f in res["files"]}

    assert "app.py" in paths
    assert "README.md" in paths
    assert "node_modules/ignored.js" not in paths
    assert res["primary_language"] == "Python"
    assert res["source_files_count"] == 1
