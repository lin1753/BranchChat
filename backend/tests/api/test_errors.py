"""Schema validation and error handling boundary tests."""

import uuid

import pytest
from fastapi.testclient import TestClient


class TestHealth:
    """GET /health"""

    def test_returns_ok(self, client: TestClient, db_session):
        r = client.get("/health")
        assert r.status_code == 200
        assert r.json() == {"data": {"status": "ok"}}


class TestRepoNotFound:
    """All repo endpoints should return 404 for unknown IDs."""

    def fake_id(self):
        return str(uuid.uuid4())

    def test_get_repo_404(self, client: TestClient, db_session):
        r = client.get(f"/api/repos/{self.fake_id()}")
        assert r.status_code == 404
        # FastAPI HTTPException with detail dict
        detail = r.json()
        if "error" in detail:
            assert detail["error"]["code"] == "not_found"
        elif "detail" in detail:
            assert "not_found" in str(detail["detail"])

    def test_rename_repo_404(self, client: TestClient, db_session):
        r = client.patch(f"/api/repos/{self.fake_id()}", json={"name": "x"})
        assert r.status_code == 404

    def test_delete_repo_404(self, client: TestClient, db_session):
        r = client.delete(f"/api/repos/{self.fake_id()}")
        assert r.status_code == 404

    def test_timeline_404(self, client: TestClient, db_session):
        r = client.get(f"/api/repos/{self.fake_id()}/timeline")
        assert r.status_code == 404


class TestSnapshotNotFound:
    """Snapshot endpoint should return 404."""

    def test_404_for_unknown_snapshot(self, client: TestClient, db_session):
        r = client.get(f"/api/snapshots/{uuid.uuid4()}")
        assert r.status_code == 404


class TestBranchNotFound:
    """Branch endpoints return 404/400 for unknown IDs."""

    def fake_id(self):
        return str(uuid.uuid4())

    def test_get_branch_404(self, client: TestClient, db_session):
        r = client.get(f"/api/branches/{self.fake_id()}")
        assert r.status_code == 404

    def test_get_messages_unknown_branch(self, client: TestClient, db_session):
        r = client.get(f"/api/branches/{self.fake_id()}/messages")
        # Branch not found → AppException with code "not_found" → 400 in router
        assert r.status_code in (400, 404)


class TestDiffReportNotFound:
    """Diff report 404."""

    def test_404(self, client: TestClient, db_session):
        r = client.get(f"/api/diff-reports/{uuid.uuid4()}")
        assert r.status_code == 404


class TestValidationErrors:
    """Input validation edge cases."""

    def test_import_missing_repo_name(self, client: TestClient, db_session):
        import io

        payload = {"friend_name": "test"}
        files = {"file": ("f.json", io.BytesIO(b"{}"), "application/json")}
        r = client.post("/api/imports", data=payload, files=files)
        assert r.status_code in (400, 422)

    def test_rename_repo_empty_name(self, client: TestClient, db_session):
        r = client.patch(f"/api/repos/{uuid.uuid4()}", json={"name": ""})
        assert r.status_code == 422

    def test_send_empty_message_to_unknown_branch(self, client: TestClient, db_session):
        r = client.post(f"/api/branches/{uuid.uuid4()}/messages", json={"message": ""})
        assert r.status_code != 200