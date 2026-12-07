import json
import os
import subprocess
from app.repository_mining.git_miner import GitHistoryMiner, hash_author_identifier


def test_git_miner_parses_history_cochanges_and_hashes_emails(tmp_path):
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()

    def git(*args, author="Dev One", email="dev1@private.test"):
        env = {
            **os.environ,
            "GIT_AUTHOR_NAME": author,
            "GIT_AUTHOR_EMAIL": email,
            "GIT_COMMITTER_NAME": author,
            "GIT_COMMITTER_EMAIL": email,
        }
        subprocess.run(["git", "-C", str(repo_dir), *args], check=True, capture_output=True, env=env)

    git("init")
    (repo_dir / "x.py").write_text("a = 1\n", encoding="utf-8")
    (repo_dir / "y.py").write_text("b = 2\n", encoding="utf-8")
    git("add", "x.py", "y.py")
    git("commit", "-m", "feat: add x and y")

    (repo_dir / "x.py").write_text("a = 2\n", encoding="utf-8")
    git("add", "x.py")
    git("commit", "-m", "fix: resolve issue #42 crash")

    res = GitHistoryMiner(str(repo_dir), max_commits=20).mine()
    assert res["total_commits"] == 2
    assert res["file_churn"]["x.py"]["defect_fixes"] == 1
    assert res["co_change_counts"]["x.py"]["y.py"] == 1
    assert "dev1@private.test" not in json.dumps(res)
    assert len(hash_author_identifier("dev1@private.test")) == 12
