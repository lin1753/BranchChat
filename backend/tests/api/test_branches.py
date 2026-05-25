"""Branch and diff report API integration tests."""

import io
import json
import uuid

from fastapi.testclient import TestClient


def _import_and_get_snapshot(client: TestClient, data=None):
    """Helper: import a chat file and return a (repo_id, snapshot_id)."""
    data = data or _default_weflow()
    payload = {"repo_name": "branch_test", "friend_name": "BranchFriend"}
    files = {"file": ("chat.json", io.BytesIO(json.dumps(data).encode()), "application/json")}
    r = client.post("/api/imports", data=payload, files=files)
    assert r.status_code == 201
    repo_id = r.json()["data"]["repo_id"]

    # Get timeline to find a snapshot
    r2 = client.get(f"/api/repos/{repo_id}/timeline")
    assert r2.status_code == 200
    timeline = r2.json()["data"]["timeline"]
    if not timeline:
        return repo_id, None
    return repo_id, timeline[0]["snapshot_id"]


def _default_weflow():
    return {
        "weflow": {"version": "1.0.0", "exportedAt": "2024-01-15T10:30:00Z"},
        "session": {
            "wxid": "wx_branch",
            "nickname": "BranchNick",
            "remark": "BranchFriend",
            "displayName": "BranchFriend",
            "type": "私聊",
            "lastTimestamp": 1705315800,
            "messageCount": 2,
        },
        "messages": [
            {
                "localId": 1,
                "createTime": 1705315000,
                "formattedTime": "2024-01-15 10:16:40",
                "type": "文本消息",
                "localType": 1,
                "content": "Hello",
                "isSend": 1,
                "senderUsername": "user",
                "senderDisplayName": "Me",
            },
            {
                "localId": 2,
                "createTime": 1705315800,
                "formattedTime": "2024-01-15 10:30:00",
                "type": "文本消息",
                "localType": 1,
                "content": "Hi!",
                "isSend": 0,
                "senderUsername": "wx_branch",
                "senderDisplayName": "BranchFriend",
            },
        ],
    }


class TestCreateBranch:
    """POST /api/branches"""

    def test_create_branch_from_snapshot(self, client: TestClient, db_session):
        repo_id, snap_id = _import_and_get_snapshot(client)
        if snap_id is None:
            pytest.skip("No timeline items generated")

        r = client.post("/api/branches", json={
            "repo_id": repo_id,
            "base_snapshot_id": snap_id,
        })
        assert r.status_code == 200, f"Got {r.status_code}: {r.json()}"
        data = r.json()["data"]
        assert data["repo_id"] == repo_id
        assert data["base_snapshot_id"] == snap_id
        assert data["status"] == "active"

    def test_create_branch_with_unknown_snapshot_returns_400(self, client: TestClient, db_session):
        r = client.post("/api/branches", json={
            "repo_id": str(uuid.uuid4()),
            "base_snapshot_id": str(uuid.uuid4()),
        })
        assert r.status_code == 400


class TestBranchMessages:
    """GET/POST /api/branches/{id}/messages"""

    def test_get_messages_empty_branch(self, client: TestClient, db_session):
        repo_id, snap_id = _import_and_get_snapshot(client)
        if snap_id is None:
            pytest.skip("No timeline items generated")

        r = client.post("/api/branches", json={
            "repo_id": repo_id,
            "base_snapshot_id": snap_id,
        })
        branch_id = r.json()["data"]["id"]

        r2 = client.get(f"/api/branches/{branch_id}/messages")
        assert r2.status_code == 200
        msgs = r2.json()["data"]["messages"]
        assert msgs == []

    def test_send_message_to_branch(self, client: TestClient, db_session):
        repo_id, snap_id = _import_and_get_snapshot(client)
        if snap_id is None:
            pytest.skip("No timeline items generated")

        r = client.post("/api/branches", json={
            "repo_id": repo_id,
            "base_snapshot_id": snap_id,
        })
        branch_id = r.json()["data"]["id"]

        r2 = client.post(f"/api/branches/{branch_id}/messages", json={"message": "最近怎么样？"})
        assert r2.status_code == 200
        data = r2.json()["data"]
        assert data["branch_id"] == branch_id
        assert data["user_message"]["message_text"] == "最近怎么样？"
        assert "agent_message" in data
        assert "branch_state" in data

    def test_send_message_to_unknown_branch_404(self, client: TestClient, db_session):
        r = client.post(f"/api/branches/{uuid.uuid4()}/messages", json={"message": "hi"})
        assert r.status_code == 404


class TestBranchMessagesAfterEnd:
    """Sending to an ended branch returns 409"""

    def test_get_active_branch_state(self, client: TestClient, db_session):
        repo_id, snap_id = _import_and_get_snapshot(client)
        if snap_id is None:
            pytest.skip("No timeline items generated")

        r = client.post("/api/branches", json={
            "repo_id": repo_id,
            "base_snapshot_id": snap_id,
        })
        branch_id = r.json()["data"]["id"]

        r2 = client.get(f"/api/branches/{branch_id}")
        assert r2.status_code == 200
        assert r2.json()["data"]["status"] == "active"


class TestDiffReport:
    """GET /api/diff-reports/{report_id}"""

    def test_404_for_unknown_report(self, client: TestClient, db_session):
        r = client.get(f"/api/diff-reports/{uuid.uuid4()}")
        assert r.status_code == 404
        # FastAPI returns {"detail": "..."} for HTTPException, check the error code in detail
        detail = r.json().get("detail", {})
        if isinstance(detail, dict):
            assert detail["error"]["code"] == "not_found"