import pytest
from app.repository_mining.cloner import RepositoryCloner


def test_cloner_normalize_and_reject_invalid_urls():
    url, owner, name = RepositoryCloner.normalize_github_url("https://github.com/Tiangolo/SQLModel.git/")
    assert url == "https://github.com/tiangolo/sqlmodel"
    assert owner == "tiangolo"
    assert name == "sqlmodel"

    for bad in ("", "C:/Users/demo", "http://github.com/a/b", "https://gitlab.com/a/b", "https://github.com/onlyowner"):
        with pytest.raises(ValueError):
            RepositoryCloner.normalize_github_url(bad)
