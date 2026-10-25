from app.load_test import percentile, run_scenario


def test_percentile_uses_nearest_rank():
    assert percentile([10, 20, 30, 40], 50) == 20
    assert percentile([10, 20, 30, 40], 95) == 40


def test_scenario_reports_success_replays_and_isolation():
    event_results = {}
    sender_conversations = {}

    def fake_send(sender_id, event_id, text):
        if event_id in event_results:
            return 200, {**event_results[event_id], "duplicate": True}
        conversation_id = sender_conversations.setdefault(sender_id, f"conversation-{sender_id}")
        result = {
            "accepted": True,
            "duplicate": False,
            "conversationId": conversation_id,
            "messageId": f"message-{event_id}",
            "reply": "A reply",
        }
        event_results[event_id] = result
        return 202, result

    report = run_scenario(fake_send, customers=4, turns=2, workers=2, replay_checks=2)

    assert report["offeredEvents"] == 8
    assert report["runId"] == "test"
    assert report["successfulEvents"] == 8
    assert report["successRate"] == 1.0
    assert report["uniqueConversations"] == 4
    assert report["crossConversationLeaks"] == 0
    assert report["missedReplies"] == 0
    assert report["replayChecks"] == 2
    assert report["replayFailures"] == 0

