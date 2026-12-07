from app.static_analysis.dependency_extractor import DependencyExtractor


def test_dependency_extractor_parses_requirements_and_package_json(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastapi==0.115.0\npydantic>=2.0\n# comment\n", encoding="utf-8")
    (tmp_path / "package.json").write_text(
        '{"dependencies": {"react": "^19.0.0"}, "devDependencies": {"vite": "^8.0.0"}}',
        encoding="utf-8",
    )

    res = DependencyExtractor.extract_dependencies(str(tmp_path))
    assert "requirements.txt" in res["manifests_found"]
    assert "package.json" in res["manifests_found"]
    assert res["total_dependencies"] >= 4
