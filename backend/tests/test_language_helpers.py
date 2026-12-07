from pathlib import Path
from app.static_analysis.language_helpers import (
    compute_language_breakdown,
    inspect_file_entry,
)


def test_language_helpers_inspect_and_aggregate(tmp_path: Path):
    py_file = tmp_path / "main.py"
    py_file.write_text("def hello():\n    return 'world'\n", encoding="utf-8")
    md_file = tmp_path / "README.md"
    md_file.write_text("# Docs\n", encoding="utf-8")

    e1 = inspect_file_entry(py_file, tmp_path, tmp_path.resolve(), 100_000)
    e2 = inspect_file_entry(md_file, tmp_path, tmp_path.resolve(), 100_000)
    assert e1 is not None and e1["is_source_code"] is True
    assert e2 is not None and e2["is_source_code"] is False

    pcts, primary = compute_language_breakdown([e1], source_loc=e1["loc"])
    assert primary == "Python"
    assert pcts["Python"] == 100.0
