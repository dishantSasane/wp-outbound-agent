import argparse
import json
import math
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock
from typing import Callable

import httpx


Send = Callable[[str, str, str], tuple[int, dict]]


def percentile(values: list[float], rank: int) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil((rank / 100) * len(ordered)) - 1)
    return round(ordered[index], 3)


def run_scenario(
    send: Send,
    customers: int,
    turns: int,
    workers: int,
    replay_checks: int = 5,
    run_id: str = "test",
) -> dict:
    if customers < 1 or turns < 2 or workers < 1:
        raise ValueError("customers and workers must be positive; turns must be at least 2")

    records: list[dict] = []
    record_lock = Lock()
    started = time.perf_counter()

    def run_customer(index: int) -> list[dict]:
        sender_id = f"+919{index:09d}"
        customer_records = []
        messages = ["Hello"] + [
            "I want a 2 BHK in Powai under 2 crore" for _ in range(turns - 1)
        ]
        for turn, message in enumerate(messages):
            event_id = f"{run_id}-load-{index}-{turn}"
            request_started = time.perf_counter()
            try:
                status, payload = send(sender_id, event_id, message)
                error = None
            except Exception as exc:  # the report must retain failed attempts
                status, payload, error = 0, {}, type(exc).__name__
            customer_records.append(
                {
                    "senderId": sender_id,
                    "eventId": event_id,
                    "text": message,
                    "status": status,
                    "payload": payload,
                    "error": error,
                    "latencyMs": (time.perf_counter() - request_started) * 1000,
                }
            )
        return customer_records

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(run_customer, index) for index in range(customers)]
        for future in as_completed(futures):
            with record_lock:
                records.extend(future.result())

    elapsed = time.perf_counter() - started
    successful = [r for r in records if r["status"] == 202 and r["payload"].get("accepted")]
    sender_conversations: dict[str, set[str]] = {}
    for record in successful:
        sender_conversations.setdefault(record["senderId"], set()).add(
            record["payload"].get("conversationId")
        )
    conversation_senders: dict[str, set[str]] = {}
    for sender, conversation_ids in sender_conversations.items():
        for conversation_id in conversation_ids:
            conversation_senders.setdefault(conversation_id, set()).add(sender)

    replay_failures = 0
    for record in records[: min(replay_checks, len(records))]:
        try:
            status, payload = send(record["senderId"], record["eventId"], record["text"])
            if status != 200 or payload.get("duplicate") is not True:
                replay_failures += 1
        except Exception:
            replay_failures += 1

    latencies = [record["latencyMs"] for record in records]
    offered = len(records)
    return {
        "runId": run_id,
        "customers": customers,
        "turnsPerCustomer": turns,
        "workers": workers,
        "offeredEvents": offered,
        "successfulEvents": len(successful),
        "successRate": round(len(successful) / offered, 6),
        "elapsedSeconds": round(elapsed, 3),
        "throughputPerSecond": round(offered / elapsed, 3),
        "latencyMs": {
            "p50": percentile(latencies, 50),
            "p95": percentile(latencies, 95),
            "p99": percentile(latencies, 99),
        },
        "uniqueConversations": len(conversation_senders),
        "crossConversationLeaks": sum(
            1 for senders in conversation_senders.values() if len(senders) > 1
        ),
        "missedReplies": sum(
            1 for record in successful if not record["payload"].get("messageId")
        ),
        "duplicateBusinessReplies": len(successful)
        - len({record["payload"].get("messageId") for record in successful}),
        "replayChecks": min(replay_checks, len(records)),
        "replayFailures": replay_failures,
        "errors": [
            {"eventId": r["eventId"], "status": r["status"], "error": r["error"]}
            for r in records
            if r["status"] != 202
        ][:20],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run deterministic simulator load")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--token", required=True)
    parser.add_argument("--customers", type=int, default=200)
    parser.add_argument("--turns", type=int, default=2)
    parser.add_argument("--workers", type=int, default=25)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    with httpx.Client(base_url=args.base_url, timeout=30) as client:
        def send(sender_id: str, event_id: str, text: str):
            response = client.post(
                "/api/v1/assistant/simulator/messages",
                headers={
                    "Authorization": f"Bearer {args.token}",
                    "Idempotency-Key": event_id,
                    "X-Request-ID": event_id,
                },
                json={"senderId": sender_id, "eventId": event_id, "text": text},
            )
            return response.status_code, response.json().get("data", {})

        report = run_scenario(
            send, args.customers, args.turns, args.workers, run_id=uuid.uuid4().hex[:12]
        )
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
