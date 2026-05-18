"""Test SSE streaming endpoint for branch chat.

Usage:
  1. Start PostgreSQL and FastAPI server:
     cd backend && uvicorn app.main:app --reload
  2. Run this script:
     python test-sse-stream.py

Requires: requests, sseclient-py (pip install sseclient-py)
"""

import json
import sys
import requests

BASE_URL = "http://127.0.0.1:8000"


def find_active_branch():
    """Find an active branch to test with."""
    # Get all repos first
    resp = requests.get(f"{BASE_URL}/api/repos")
    if resp.status_code != 200:
        print(f"Failed to get repos: {resp.status_code}")
        return None

    repos = resp.json().get("data", [])
    if not repos:
        print("No repos found. Import data first.")
        return None

    # Get branches from first repo's timeline
    repo_id = repos[0].get("id")
    resp = requests.get(f"{BASE_URL}/api/repos/{repo_id}/timeline")
    if resp.status_code != 200:
        print(f"Failed to get timeline: {resp.status_code}")
        return None

    timeline = resp.json().get("data", {})
    for commit in timeline.get("timeline", []):
        snapshot_id = commit.get("snapshot_id")
        if snapshot_id:
            # Create a new branch from this snapshot
            resp = requests.post(
                f"{BASE_URL}/api/branches",
                json={"repo_id": repo_id, "base_snapshot_id": snapshot_id},
            )
            if resp.status_code == 200:
                branch = resp.json().get("data", {})
                print(f"Created branch: {branch.get('id')} from snapshot {snapshot_id}")
                return branch.get("id")

    print("Could not create a branch from any snapshot.")
    return None


def test_sse_stream(branch_id: str):
    """Test SSE streaming endpoint."""
    url = f"{BASE_URL}/api/branches/{branch_id}/messages/stream"
    payload = {"message": "你好，最近怎么样？"}

    print(f"\nSending message to SSE stream: {url}")
    print(f"Message: {payload['message']}\n")
    print("=" * 60)

    try:
        resp = requests.post(url, json=payload, stream=True, headers={"Accept": "text/event-stream"})
        resp.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        return

    full_text = ""
    for line in resp.iter_lines(decode_unicode=True):
        if not line:
            continue
        if not line.startswith("data: "):
            continue

        data_str = line[6:]
        try:
            event = json.loads(data_str)
        except json.JSONDecodeError:
            print(f"[MALFORMED] {data_str[:100]}")
            continue

        event_type = event.get("type", "")

        if event_type == "user_message":
            print(f"\n[USER_MESSAGE] id={event.get('id')} seq={event.get('sequence_no')}")
            print(f"  text: {event.get('message_text')}")

        elif event_type == "chunk":
            text = event.get("text", "")
            full_text += text
            print(text, end="", flush=True)

        elif event_type == "reply_complete":
            print(f"\n\n[REPLY_COMPLETE #{event.get('index')}]")
            print(f"  id={event.get('id')} seq={event.get('sequence_no')}")
            print(f"  text: {event.get('message_text')}")

        elif event_type == "branch_state":
            print(f"\n[BRANCH_STATE] status={event.get('status')} ended={event.get('ended')}")
            if event.get("ended"):
                print(f"  reason: {event.get('ending_reason')}")
                print(f"  summary: {event.get('ending_summary')}")
                if event.get("diff_report_id"):
                    print(f"  diff_report_id: {event.get('diff_report_id')}")

        elif event_type == "error":
            print(f"\n[ERROR] {event.get('code')}: {event.get('message')}")

        elif event_type == "done":
            print(f"\n[DONE]")

        else:
            print(f"\n[UNKNOWN EVENT] {event_type}: {data_str[:100]}")

    print("\n" + "=" * 60)
    print(f"\nFull accumulated text length: {len(full_text)} chars")
    print("SSE stream test completed.")


def test_non_stream_fallback(branch_id: str):
    """Test that the non-streaming endpoint still works."""
    url = f"{BASE_URL}/api/branches/{branch_id}/messages"
    payload = {"message": "今天天气不错"}

    print(f"\nTesting non-streaming endpoint: {url}")
    resp = requests.post(url, json=payload)

    if resp.status_code == 200:
        data = resp.json().get("data", {})
        print(f"  agent_message: {data.get('agent_message', {}).get('message_text')}")
        print(f"  branch_state: {data.get('branch_state', {}).get('status')}")
        print("  Non-streaming endpoint OK")
    else:
        print(f"  Failed: {resp.status_code} {resp.text}")


if __name__ == "__main__":
    print("SSE Streaming Endpoint Test")
    print("-" * 40)

    # Check server is running
    try:
        resp = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"Server health: {resp.json()}")
    except Exception:
        print("ERROR: FastAPI server is not running at http://127.0.0.1:8000")
        print("Start it with: cd backend && uvicorn app.main:app --reload")
        sys.exit(1)

    # Find or create branch
    if len(sys.argv) > 1:
        branch_id = sys.argv[1]
        print(f"Using provided branch_id: {branch_id}")
    else:
        branch_id = find_active_branch()

    if not branch_id:
        print("ERROR: No branch available for testing.")
        sys.exit(1)

    # Test SSE stream
    test_sse_stream(branch_id)

    # Test non-stream fallback (create another branch for this)
    if len(sys.argv) <= 1:
        branch_id2 = find_active_branch()
        if branch_id2:
            test_non_stream_fallback(branch_id2)
