from fastapi.testclient import TestClient

from app.main import app
from app.models.repository import Repository

client = TestClient(app)


def test_repositories_list_detail_and_delete_conflict(test_db):
    with test_db() as db:
        completed = Repository(
            url="https://github.com/acme/alpha",
            name="alpha",
            owner="acme",
            status="completed",
            progress_stage="Completed",
            progress_percent=100.0,
        )
        running = Repository(
            url="https://github.com/acme/beta",
            name="beta",
            owner="acme",
            status="analyzing",
            progress_stage="Cloning",
            progress_percent=10.0,
        )
        db.add_all([completed, running])
        db.commit()
        db.refresh(completed)
        db.refresh(running)
        cid, rid = completed.id, running.id

    lst = client.get("/api/repositories")
    assert lst.status_code == 200
    assert len(lst.json()) == 2

    detail = client.get(f"/api/repositories/{cid}")
    assert detail.status_code == 200
    assert detail.json()["name"] == "alpha"

    assert client.get("/api/repositories/999999").status_code == 404
    assert client.delete(f"/api/repositories/{rid}").status_code == 409
    assert client.delete("/api/repositories/999999").status_code == 404
