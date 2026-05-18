#!/usr/bin/env python3
"""MVP Test Script (Non-interactive) - Run with: python test-mvp-auto.py [1|2|3|4]"""

import json
import os
import sys
import requests
from pathlib import Path

def check_server():
    """Check if server is running."""
    print("\n=== 1. Checking Server ===")
    try:
        resp = requests.get("http://localhost:8000/health", timeout=5)
        if resp.json().get("data", {}).get("status") == "ok":
            print("OK - Server running")
            return True
    except Exception as e:
        print(f"ERROR - Server not running: {e}")
        print("Start with: .\\venv\\Scripts\\uvicorn app.main:app --reload --port 8000")
        return False

def select_dataset_auto(choice="1"):
    """Select test dataset automatically."""
    data_dir = Path(r"D:\Project\ChatBranch\data\testdata")

    files = sorted([f for f in data_dir.glob("*.json")])
    if len(files) < 4:
        print(f"Error: Expected 4 files, found {len(files)}")
        sys.exit(1)

    print("\n=== Select Dataset ===")
    print("[1] Dataset A - IC Liu (Cold/Transaction) ***")
    print("[2] Dataset B - HR Zhang (Future info test) ***")
    print("[3] Dataset C - Mei Shuxue (Normal chat)")
    print("[4] Dataset D - Zhu Jiachao (Long history)")
    print(f"> {choice}")

    file_map = {
        "1": (files[2], "Test_A_IC", "IC"),  # 集成电路刘容均
        "2": (files[3], "Test_B_HR", "HR"),  # 虎牙HR
        "3": (files[1], "Test_C_Mei", "Mei"),  # 梅书雪
        "4": (files[0], "Test_D_Zhu", "Zhu"),  # 朱家潮
    }

    if choice not in file_map:
        print(f"Invalid choice: {choice}")
        sys.exit(1)

    return file_map[choice]

def import_dataset(file_path, repo_name, friend_name):
    """Import dataset via API."""
    print(f"\n=== 2. Importing: {file_path.name} ===")

    url = "http://localhost:8000/api/imports"

    with open(file_path, 'rb') as f:
        files = {'file': (file_path.name, f, 'application/json')}
        data = {'repo_name': repo_name, 'friend_name': friend_name}

        resp = requests.post(url, files=files, data=data)

    result = resp.json()
    if resp.status_code != 201:
        print(f"Import failed: {result}")
        sys.exit(1)

    print(f"Import Success!")
    print(f" Repo ID: {result['data']['repo_id']}")
    print(f" Messages: {result['data']['import_summary']['message_count']}")
    print(f" Commits: {result['data']['import_summary']['commit_count']}")
    print(f" Snapshots: {result['data']['import_summary']['snapshot_count']}")

    return result['data']['repo_id'], result['data']['import_summary']['snapshot_count']

def get_timeline(repo_id):
    """Get repo timeline."""
    print("\n=== 3. Getting Timeline ===")

    resp = requests.get(f"http://localhost:8000/api/repos/{repo_id}/timeline")
    result = resp.json()

    commits = result.get('data', {}).get('timeline', [])
    print(f"Found {len(commits)} commits")

    for i, c in enumerate(commits[:3]):
        print(f" [{i}] {c.get('title', 'N/A')}")

    return commits

def create_branch(repo_id, snapshot_id):
    """Create branch from snapshot."""
    print(f"\n=== 4. Creating Branch ===")

    url = "http://localhost:8000/api/branches"
    data = {'repo_id': repo_id, 'base_snapshot_id': snapshot_id}

    resp = requests.post(url, json=data)
    result = resp.json()

    if resp.status_code not in [200, 201]:
        print(f"Failed: {result}")
        sys.exit(1)

    branch_id = result['data']['id']
    print(f"Branch created: {branch_id}")
    return branch_id

def send_message(branch_id, message):
    """Send message to branch."""
    print(f"\nYOU> {message}")

    url = f"http://localhost:8000/api/branches/{branch_id}/messages"
    resp = requests.post(url, json={'message': message})
    result = resp.json()

    if resp.status_code != 200:
        print(f"Error sending message: {resp.status_code}")
        print(f"Response: {result}")
        return False

    if 'error' in result:
        print(f"API Error: {result['error']}")
        return False

    if 'data' not in result or 'agent_message' not in result['data']:
        print(f"Unexpected response format: {result}")
        return False

    agent_msg = result['data']['agent_message']['message_text']
    # Handle Windows console encoding issues
    try:
        print(f"AI> {agent_msg}")
    except UnicodeEncodeError:
        print(f"AI> [Message received but contains Unicode characters]")
        print(f"AI> (ASCII): {agent_msg.encode('ascii', 'replace').decode('ascii')}")

    branch_state = result['data']['branch_state']
    if branch_state.get('ended'):
        print(f"\n*** BRANCH ENDED ***")
        print(f"Reason: {branch_state.get('ending_reason')}")
        if result['data'].get('diff_report_id'):
            print(f"Diff Report: {result['data']['diff_report_id']}")
        return True

    return False

def test_branch_chat_auto(branch_id, test_type):
    """Automated branch chat test with pre-defined messages."""
    print("\n=== Branch Chat (Automated Test) ===")

    if test_type == "2":  # HR
        print("[Test: Ask about interview result - AI should NOT know future]")
    elif test_type == "1":  # IC
        print("[Test: Try to get comfort - AI should NOT comfort]")

    # Pre-defined test messages
    test_messages = {
        "1": ["我之前态度是不是不太好？", "其实我挺后悔的"],
        "2": ["后来面试结果怎么样了？通过了吗？", "入职了吗？"],
        "3": ["你好，最近怎么样？", "在忙什么呢？"],
        "4": ["测试消息 1", "测试消息 2"]
    }

    messages = test_messages.get(test_type, [])
    if not messages:
        print("No test messages defined, skipping")
        return

    for msg in messages:
        if send_message(branch_id, msg):
            print("\nBranch ended during testing")
            return

    print("\nTest messages complete")

def main():
    # Get choice from command line or default to 1
    choice = sys.argv[1] if len(sys.argv) > 1 else "1"

    # Check server
    if not check_server():
        sys.exit(1)

    # Select dataset
    file_path, repo_name, friend_name = select_dataset_auto(choice)

    # Import
    repo_id, snapshot_count = import_dataset(file_path, repo_name, friend_name)

    if snapshot_count == 0:
        print("\nWARNING: No snapshots generated! Cannot create branch.")
        sys.exit(1)

    # Get timeline
    commits = get_timeline(repo_id)
    if not commits:
        print("No commits found")
        sys.exit(1)

    # Use first commit
    idx = 0
    commit = commits[idx]
    snapshot_id = commit['snapshot_id']
    print(f"Using snapshot: {snapshot_id}")

    # Create branch
    branch_id = create_branch(repo_id, snapshot_id)

    # Chat test
    test_branch_chat_auto(branch_id, choice)

    print("\n=== Test Complete! ===")

if __name__ == "__main__":
    main()
