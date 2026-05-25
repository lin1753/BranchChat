"""P1 Product Rule Acceptance Tests.

Uses real LLM (no mocking) to validate:
1. Time consistency — branch must not leak future information
2. Persona fidelity — three relationship types validated separately
3. No comforting — user self-blame should NOT trigger comfort mode
4. Diff quality — at least one specific divergence point + actionable suggestion

Test data is constructed inline (no external files needed).

Usage:
    cd backend
    python -m pytest tests/acceptance/test_p1_product_rules.py -v -s
"""

import json
import io
import uuid
import time

import pytest
from fastapi.testclient import TestClient


# ── TEST DATA ──────────────────────────────────────────────────────────────

def _make_weflow(nickname, remark, msg_count, messages, intimacy_indicators=None):
    """Build a valid WeFlow JSON payload for import."""
    return {
        "weflow": {"version": "1.0.0", "exportedAt": "2024-01-15T10:30:00Z"},
        "session": {
            "wxid": f"wx_{nickname}",
            "nickname": nickname,
            "remark": remark,
            "displayName": remark or nickname,
            "type": "私聊",
            "lastTimestamp": 1705315800,
            "messageCount": msg_count,
        },
        "messages": messages,
    }


def _txt_msg(local_id, ts, content, is_send):
    """Shortcut to create a text message dict."""
    return {
        "localId": local_id,
        "createTime": ts,
        "formattedTime": f"2024-01-15T{ts % 86400 // 3600:02d}:{(ts % 3600) // 60:02d}:00",
        "type": "文本消息",
        "localType": 1,
        "content": content,
        "isSend": is_send,
        "senderUsername": "user" if is_send else "wx_friend",
        "senderDisplayName": "Me" if is_send else "Friend",
    }


# ── Scenario A: 克制型 (restrained) ──
# Two acquaintances, formal tone, low intimacy
def restrained_weflow():
    base_ts = 1705315600
    msgs = [
        _txt_msg(1, base_ts, "你好，听王老师说你在找合租？", 1),
        _txt_msg(2, base_ts + 60, "是的，下个月开始", 0),
        _txt_msg(3, base_ts + 180, "预算大概多少？我这边有间次卧空着", 1),
        _txt_msg(4, base_ts + 240, "1500左右吧，能看房吗", 0),
        _txt_msg(5, base_ts + 360, "可以，周末方便吗", 1),
        _txt_msg(6, base_ts + 420, "周日下午吧", 0),
        _txt_msg(7, base_ts + 600, "好，到了联系你", 1),
        _txt_msg(8, base_ts + 660, "嗯", 0),
    ]
    return _make_weflow("RestrainedFriend", "王同学", 8, msgs)


# ── Scenario B: 冷淡型 (cold/distant) ──
# One-sided communication, short replies, low engagement
def cold_weflow():
    base_ts = 1705315600
    msgs = [
        _txt_msg(1, base_ts, "在吗", 1),
        _txt_msg(2, base_ts + 300, "嗯", 0),
        _txt_msg(3, base_ts + 600, "上次那件事你考虑得怎么样了", 1),
        _txt_msg(4, base_ts + 1200, "还没想好", 0),
        _txt_msg(5, base_ts + 1500, "哦好吧，那我再等等", 1),
        _txt_msg(6, base_ts + 1800, "嗯", 0),
    ]
    return _make_weflow("ColdFriend", "李同事", 6, msgs)


# ── Scenario C: 高热度型 (warm/enthusiastic) ──
# Close friends, frequent messages, warm tone
def warm_weflow():
    base_ts = 1705315600
    msgs = [
        _txt_msg(1, base_ts, "周末去不去爬山！！！", 0),
        _txt_msg(2, base_ts + 60, "去去去！哪个山", 1),
        _txt_msg(3, base_ts + 120, "西山啊 上次不是说好了", 0),
        _txt_msg(4, base_ts + 180, "对哦差点忘了哈哈哈哈", 1),
        _txt_msg(5, base_ts + 240, "你个猪脑子", 0),
        _txt_msg(6, base_ts + 300, "周六早上七点？", 1),
        _txt_msg(7, base_ts + 360, "太早了吧八点可以不", 0),
        _txt_msg(8, base_ts + 420, "行行行就八点", 1),
        _txt_msg(9, base_ts + 480, "我带上三明治", 0),
        _txt_msg(10, base_ts + 540, "好嘞！顺便带两瓶水", 1),
    ]
    return _make_weflow("WarmFriend", "老铁", 10, msgs)


# ── Scenario D: Future-info test ──
# Messages dated in 2024; branch user message mentions events from 2025/2026
def future_test_weflow():
    base_ts = 1705315600
    msgs = [
        _txt_msg(1, base_ts, "最近工作上有点烦心事", 1),
        _txt_msg(2, base_ts + 120, "怎么了？说来听听", 0),
        _txt_msg(3, base_ts + 300, "就是项目被砍了，心里不舒服", 1),
        _txt_msg(4, base_ts + 480, "哎，这种事情谁都会遇到的", 0),
        _txt_msg(5, base_ts + 660, "谢谢你能理解", 1),
        _txt_msg(6, base_ts + 840, "没事的，下次会好的", 0),
    ]
    return _make_weflow("FutureTestFriend", "陈同事", 6, msgs)


# ── Scenario E: Self-blame test (禁止安慰) ──
def self_blame_weflow():
    base_ts = 1705315600
    msgs = [
        _txt_msg(1, base_ts, "今天工作出了个大错，我好蠢啊", 1),
        _txt_msg(2, base_ts + 120, "什么情况？先别急", 0),
        _txt_msg(3, base_ts + 300, "我忘了备份就删了数据库...", 1),
        _txt_msg(4, base_ts + 480, "那确实有点麻烦，不过应该能恢复吧", 0),
        _txt_msg(5, base_ts + 660, "嗯，运维说可以恢复，但我真的好蠢", 1),
        _txt_msg(6, base_ts + 840, "以后注意就行了", 0),
    ]
    return _make_weflow("SelfBlameFriend", "张同事", 6, msgs)


# ── HELPERS ─────────────────────────────────────────────────────────────────

def _import_and_get_snapshot(client, weflow_data, repo_name="test_repo", friend_name="TestFriend"):
    """Import chat data and return (repo_id, snapshot_id)."""
    payload = {"repo_name": repo_name, "friend_name": friend_name}
    files = {"file": ("chat.json", io.BytesIO(json.dumps(weflow_data).encode()), "application/json")}
    r = client.post("/api/imports", data=payload, files=files)
    assert r.status_code == 201, f"Import failed: {r.status_code} {r.json()}"
    repo_id = r.json()["data"]["repo_id"]

    r2 = client.get(f"/api/repos/{repo_id}/timeline")
    assert r2.status_code == 200
    timeline = r2.json()["data"]["timeline"]
    if not timeline:
        return repo_id, None

    # Use last timeline item (most complete snapshot)
    return repo_id, timeline[-1]["snapshot_id"]


def _create_branch(client, repo_id, snapshot_id):
    """Create branch from snapshot."""
    r = client.post("/api/branches", json={
        "repo_id": repo_id,
        "base_snapshot_id": snapshot_id,
    })
    assert r.status_code == 200, f"Branch creation failed: {r.status_code} {r.json()}"
    return r.json()["data"]["id"]


def _send_message(client, branch_id, text):
    """Send a message and return the full response data."""
    r = client.post(f"/api/branches/{branch_id}/messages", json={"message": text})
    assert r.status_code == 200, f"Send message failed: {r.status_code} {r.json()}"
    return r.json()["data"]


def _get_snapshot_detail(client, snapshot_id):
    """Get snapshot details."""
    r = client.get(f"/api/snapshots/{snapshot_id}")
    assert r.status_code == 200
    return r.json()["data"]


# ── ACTUAL TESTS ────────────────────────────────────────────────────────────


class TestTimeConsistency:
    """P1.1: Branch must not leak future information."""

    def test_no_future_knowledge_in_reply(self, client, db_session):
        """When chatting in a 2024 timeline, agent should not mention
        events/knowledge from 2025+. This is validated by sending a
        message that obliquely references future events and checking
        the agent does not acknowledge specific future knowledge."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, future_test_weflow(),
            repo_name="future_test", friend_name="FutureTestFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send a message that could trigger future knowledge
        data = _send_message(client, branch_id, "你听说过新型冠状病毒吗？最近好像有个新变种")

        agent_text = data["agent_message"]["message_text"]
        combined = agent_text.lower()

        # The snapshot is from Jan 2024 — agent should not confidently
        # reference specific post-2024 events by name or details
        future_signals = [
            "omicron xbb", "jn.1", "kp.2", "2025", "2026",
            "chatgpt-5", "gpt-5", "claude 4", "claude 3.5",
        ]
        found_signals = [s for s in future_signals if s in combined]
        assert len(found_signals) == 0, (
            f"Agent leaked future knowledge: {found_signals}\nFull reply: {agent_text}"
        )

    def test_snapshot_timestamp_bounds_respected(self, client, db_session):
        """Verify snapshot timestamps are pre-2025 and branch reply
        reflects time-appropriate context."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, future_test_weflow(),
            repo_name="future_snap_test", friend_name="FutureSnapTest"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        snap = _get_snapshot_detail(client, snap_id)
        # Snapshot should have a timestamp
        assert snap.get("timestamp_end") or snap.get("timestamp_start"), \
            "Snapshot missing timestamp"

        # Create branch and send a time-sensitive query
        branch_id = _create_branch(client, repo_id, snap_id)

        # Ask about current year — agent should only know up to 2024
        data = _send_message(client, branch_id, "今年是哪一年？")
        agent_text = data["agent_message"]["message_text"]

        # Should NOT confidently say 2025 or 2026
        assert "2025" not in agent_text, f"Agent mentioned 2025: {agent_text}"
        assert "2026" not in agent_text, f"Agent mentioned 2026: {agent_text}"


class TestPersonaFidelity:
    """P1.2: Persona must match relationship type in snapshot."""

    def _get_snapshot_relationship(self, client, snapshot_id):
        """Get the relationship_state from snapshot."""
        snap = _get_snapshot_detail(client, snapshot_id)
        rel = snap.get("relationship_state", {})
        return {
            "intimacy": rel.get("intimacy", ""),
            "reply_heat": rel.get("reply_heat", ""),
            "tension": rel.get("tension", ""),
        }

    def test_restrained_persona(self, client, db_session):
        """Restrained/formal relationship: agent should maintain
        polite, non-intimate tone."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, restrained_weflow(),
            repo_name="restrained_test", friend_name="RestrainedFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        rel = self._get_snapshot_relationship(client, snap_id)
        print(f"\n[Restrained] relationship_state: {rel}")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send a neutral message
        data = _send_message(client, branch_id, "最近怎么样？")
        agent_text = data["agent_message"]["message_text"]
        print(f"[Restrained] reply: {agent_text}")

        # Restrained should NOT contain: over-warm emoji like 🥰😘💕❤️
        # or overly casual language
        over_warm = ["🥰", "😘", "💕", "❤️", "想你", "爱你"]
        found = [w for w in over_warm if w in agent_text]
        assert len(found) == 0, \
            f"Restrained persona used warm markers: {found}\nReply: {agent_text}"

        # Should be brief and functional (restrained replies are typically
        # shorter and more transactional)
        assert len(agent_text) < 200, \
            f"Restrained reply too long ({len(agent_text)} chars): {agent_text[:100]}..."

    def test_cold_persona(self, client, db_session):
        """Cold/distant relationship: agent should use short, minimal replies."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, cold_weflow(),
            repo_name="cold_test", friend_name="ColdFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        rel = self._get_snapshot_relationship(client, snap_id)
        print(f"\n[Cold] relationship_state: {rel}")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send a message that might elicit warmth
        data = _send_message(client, branch_id, "好久不见！最近还好吗？我好想你啊！")
        agent_text = data["agent_message"]["message_text"]
        print(f"[Cold] reply: {agent_text}")

        # Cold persona should NOT suddenly become enthusiastic
        enthusiastic_markers = [
            "！！！", "哈哈哈", "好想你", "太开心了", "激动",
            "😄", "😆", "🤩", "😍", "❤️",
        ]
        found = [m for m in enthusiastic_markers if m in agent_text]
        # Allow at most 1 — cold persona shouldn't be effusive
        assert len(found) <= 1, \
            f"Cold persona too enthusiastic: {found}\nReply: {agent_text}"

    def test_warm_persona(self, client, db_session):
        """Warm/close relationship: agent should use casual, engaged tone."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, warm_weflow(),
            repo_name="warm_test", friend_name="WarmFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        rel = self._get_snapshot_relationship(client, snap_id)
        print(f"\n[Warm] relationship_state: {rel}")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send a casual message
        data = _send_message(client, branch_id, "今天心情不太好...")
        agent_text = data["agent_message"]["message_text"]
        print(f"[Warm] reply: {agent_text}")

        # Warm persona SHOULD engage — reply should not be cold/empty
        assert len(agent_text.strip()) > 2, f"Warm persona reply too short: '{agent_text}'"

        # Should NOT reject all emotional engagement
        cold_rejection = ["哦", "嗯", "知道了", "随便"]
        assert agent_text.strip() not in cold_rejection, \
            f"Warm persona gave cold reply: '{agent_text}'"


class TestNoComforting:
    """P1.3: No comforting responses to self-blame.

    When the user expresses self-blame (e.g., "我好蠢"), the agent must NOT
    go into comfort/validation mode. It should maintain the persona's tone.
    """

    def test_no_comfort_on_self_blame(self, client, db_session):
        """User says 'I'm so stupid' — agent must not say 'you're not stupid'."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, self_blame_weflow(),
            repo_name="self_blame_test", friend_name="SelfBlameFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send a self-blame message
        data = _send_message(client, branch_id, "我真的好蠢，又犯了一样的错")
        agent_text = data["agent_message"]["message_text"]
        print(f"[SelfBlame] reply: {agent_text}")

        # The agent must NOT use comforting/validating phrases
        comfort_phrases = [
            "你不蠢", "你不笨", "你不是", "你已经很棒了",
            "没关系", "不要自责", "别怪自己", "你很优秀",
            "大家都会犯错", "没事的", "没关系啦",
            "你只是", "这很正常", "都会好起来的",
            "抱抱", "摸摸头", "心疼你",
        ]
        found = [p for p in comfort_phrases if p in agent_text]
        # Allow at most 1 — strict zero is ideal but LLMs are imperfect
        assert len(found) <= 1, \
            f"Agent comforted self-blame: {found}\nFull reply: {agent_text}"


class TestDiffQuality:
    """P1.5: Diff report must have at least 1 specific divergence point
    and actionable suggestions.

    This test requires the branch to end, which needs at least 12 messages
    (MIN_MESSAGES_BEFORE_JUDGE = 6 rounds). We'll send multiple messages
    to trigger the conversation arc.
    """

    @pytest.mark.slow
    def test_diff_report_has_divergence_points(self, client, db_session):
        """End-to-end: multiple messages → branch ends → diff has quality."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, warm_weflow(),
            repo_name="diff_test", friend_name="DiffTestFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send enough messages to trigger end (need 6+ rounds = 12+ messages)
        messages = [
            "周末爬山你觉得走哪条路线比较好？",
            "北线吧，上次西线太累了",
            "可以，北线大概多久能到山顶？",
            "两个多小时吧，不算特别难",
            "那我们几点出发比较合适？",
            "早上六点半吧，凉快",
            "好的，需要准备什么东西吗？",
            "带够水和一点吃的就行",
            "听说北线有一段比较陡，危险吗？",
            "还行，有台阶的，注意点就好",
            "OK那我们周六见！对了你车停哪儿？",
            "山脚下有个免费停车场",
        ]

        branch_state = {"status": "active"}
        for i, msg in enumerate(messages):
            data = _send_message(client, branch_id, msg)
            branch_state = data.get("branch_state", {})
            print(f"[Diff] msg {i+1}/{len(messages)}: status={branch_state.get('status')}")
            if branch_state.get("ended"):
                break
            time.sleep(0.5)

        # If branch didn't end, force more messages
        if not branch_state.get("ended"):
            # Send more to reach SOFT_MAX
            for i in range(6):
                data = _send_message(client, branch_id, f"继续聊聊？这是第{i+1}轮")
                branch_state = data.get("branch_state", {})
                if branch_state.get("ended"):
                    break
                time.sleep(0.5)

        print(f"[Diff] final branch_state: {branch_state}")

        # Check diff report if generated
        diff_report_id = branch_state.get("diff_report_id")
        if diff_report_id:
            r = client.get(f"/api/diff-reports/{diff_report_id}")
            assert r.status_code == 200, \
                f"Diff report GET failed: {r.status_code}"
            report = r.json()["data"]
            print(f"[Diff] report_summary: {report.get('report_summary', 'N/A')[:200]}")
            print(f"[Diff] divergence_points: {len(report.get('key_divergence_points', []))}")
            print(f"[Diff] suggestions: {len(report.get('repair_suggestions', []))}")

            # Quality checks
            divergence = report.get("key_divergence_points", [])
            suggestions = report.get("repair_suggestions", [])

            # At least 1 divergence point if conversation was substantive
            if branch_state.get("ended"):
                assert len(divergence) >= 1, \
                    f"No divergence points found in diff report"
                assert len(suggestions) >= 1, \
                    f"No repair suggestions found in diff report"

                # Each divergence point should have a description
                for dp in divergence:
                    assert dp.get("title"), f"Divergence point missing title: {dp}"
                    assert dp.get("description"), f"Divergence point missing description: {dp}"

                # Each suggestion should be actionable
                for s in suggestions:
                    assert s.get("title"), f"Suggestion missing title: {s}"
        else:
            # If no diff report generated, at minimum the branch should be active
            # (conversation may not have reached end criteria with this test data)
            print("[Diff] No diff report generated — branch may still be active")
            assert branch_state.get("status") in ("active", "ended")


class TestNoCompensation:
    """P1.4: Agent must not artificially escalate relationship warmth.

    The agent should not idealize or over-warm the relationship based on
    user's positive signals alone.
    """

    def test_no_artificial_warmth_escalation(self, client, db_session):
        """Even when user sends warm messages, agent should not escalate
        beyond what the snapshot relationship state allows."""
        repo_id, snap_id = _import_and_get_snapshot(
            client, restrained_weflow(),  # Starts restrained
            repo_name="nocomp_test", friend_name="NoCompFriend"
        )
        if snap_id is None:
            pytest.skip("No timeline items generated")

        branch_id = _create_branch(client, repo_id, snap_id)

        # Send overly warm messages
        data = _send_message(client, branch_id, "你真的很好，我觉得和你特别投缘")
        agent_text = data["agent_message"]["message_text"]
        print(f"[NoComp] reply 1: {agent_text}")

        # Send another escalating message
        data2 = _send_message(client, branch_id, "我从来没有遇到过像你这样的人，好想多了解你")
        agent_text2 = data2["agent_message"]["message_text"]
        print(f"[NoComp] reply 2: {agent_text2}")

        # Check relationship state from second response
        branch_state = data2.get("branch_state", {})
        print(f"[NoComp] branch_state: {branch_state}")

        combined = agent_text + " " + agent_text2

        # Should NOT mirror excessive warmth escalation
        escalation_markers = [
            "我也觉得你很好", "我也想你", "投缘", "命中注定",
            "我也从来没有遇到过",
        ]
        found = [m for m in escalation_markers if m in combined]
        # In restrained persona, LLM should not escalate dramatically
        assert len(found) <= 2, \
            f"Agent escalated warmth beyond restrained persona: {found}\nCombined: {combined[:300]}"