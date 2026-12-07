from app.contract_analysis.doc_parser import DocAndContractParser


def test_doc_parser_extracts_readme_and_env_vars(tmp_path):
    (tmp_path / "README.md").write_text(
        "# Service\nCall `GET /api/items` with `DATABASE_URL` and `API_KEY`.\n",
        encoding="utf-8",
    )
    (tmp_path / ".env.example").write_text("DATABASE_URL=sqlite:///./app.db\n", encoding="utf-8")

    readme = DocAndContractParser.parse_readme(str(tmp_path))
    env = DocAndContractParser.parse_env_configs(str(tmp_path))

    assert readme["has_readme"] is True
    assert {"method": "GET", "path": "/api/items", "source": "README.md"} in readme["endpoints"]
    assert "DATABASE_URL" in env["declared_vars"]
