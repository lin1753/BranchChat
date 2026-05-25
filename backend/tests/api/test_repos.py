"""Repos router integration tests."""

import uuid

from fastapi.testclient import TestClient


def _make_import_payload(extra=None):
    return {"repo_name": "测试", "friend_name": "TestFriend", **(extra or {})}


class TestListRepos:
    """GET /api/repos"""

    def test_returns_empty_list_when_no_repos(self, client: TestClient, db_session):
        r = client.get("/api/repos")
        assert r.status_code == 200
        data = r.json()["data"]
        assert isinstance(data, list)
        assert data == []

    def test_returns_repos_after_import(self, client: TestClient, db_session, sample_weflow_data):
        import json
        import io

        # 1. Import a chat file
        payload = _make_import_payload()
        files = {"file": ("test.json", io.BytesIO(json.dumps(sample_weflow_data).encode()), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        assert r.status_code == 201

        # 2. List repos
        r2 = client.get("/api/repos")
        assert r2.status_code == 200
        repos = r2.json()["data"]
        assert len(repos) == 1
        assert repos[0]["name"] == "测试"
        assert repos[0]["friend_name"] == "TestFriend"


class TestGetRepo:
    """GET /api/repos/{repo_id}"""

    def test_returns_repo_detail(self, client: TestClient, db_session, sample_weflow_data):
        import json, io

        payload = _make_import_payload()
        files = {"file": ("test.json", io.BytesIO(json.dumps(sample_weflow_data).encode()), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        repo_id = r.json()["data"]["repo_id"]

        r2 = client.get(f"/api/repos/{repo_id}")
        assert r2.status_code == 200
        detail = r2.json()["data"]
        assert detail["name"] == "测试"
        assert detail["friend_name"] == "TestFriend"
        assert "stats" in detail

    def test_404_for_unknown_id(self, client: TestClient, db_session):
        fake_id = str(uuid.uuid4())
        r = client.get(f"/api/repos/{fake_id}")
        assert r.status_code == 404


class TestRenameRepo:
    """PATCH /api/repos/{repo_id}"""

    def test_rename_succeeds(self, client: TestClient, db_session, sample_weflow_data):
        import json, io

        payload = _make_import_payload()
        files = {"file": ("test.json", io.BytesIO(json.dumps(sample_weflow_data).encode()), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        repo_id = r.json()["data"]["repo_id"]

        r2 = client.patch(f"/api/repos/{repo_id}", json={"name": "新名字"})
        assert r2.status_code == 200
        assert r2.json()["data"]["name"] == "新名字"

    def test_404_for_unknown_repo(self, client: TestClient, db_session):
        r = client.patch(f"/api/repos/{uuid.uuid4()}", json={"name": "x"})
        assert r.status_code == 404


class TestDeleteRepo:
    """DELETE /api/repos/{repo_id}"""

    def test_delete_succeeds(self, client: TestClient, db_session, sample_weflow_data):
        import json, io

        payload = _make_import_payload()
        files = {"file": ("test.json", io.BytesIO(json.dumps(sample_weflow_data).encode()), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        repo_id = r.json()["data"]["repo_id"]

        r2 = client.delete(f"/api/repos/{repo_id}")
        assert r2.status_code == 200
        assert r2.json()["data"]["deleted"] is True

        # Verify gone
        r3 = client.get(f"/api/repos/{repo_id}")
        assert r3.status_code == 404

    def test_404_for_unknown_repo(self, client: TestClient, db_session):
        r = client.delete(f"/api/repos/{uuid.uuid4()}")
        assert r.status_code == 404


class TestGetTimeline:
    """GET /api/repos/{repo_id}/timeline"""

    def test_returns_timeline_after_import(self, client: TestClient, db_session, sample_weflow_data):
        import json, io

        payload = _make_import_payload()
        files = {"file": ("test.json", io.BytesIO(json.dumps(sample_weflow_data).encode()), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        repo_id = r.json()["data"]["repo_id"]

        r2 = client.get(f"/api/repos/{repo_id}/timeline")
        assert r2.status_code == 200
        data = r2.json()["data"]
        assert "repo" in data
        assert "timeline" in data
        assert isinstance(data["timeline"], list)
        # timeline items should have commit_id, snapshot_id, title etc
        if data["timeline"]:
            item = data["timeline"][0]
            assert "commit_id" in item
            assert "snapshot_id" in item
            assert "title" in item

    def test_404_for_unknown_repo(self, client: TestClient, db_session):
        r = client.get(f"/api/repos/{uuid.uuid4()}/timeline")
        assert r.status_code == 404