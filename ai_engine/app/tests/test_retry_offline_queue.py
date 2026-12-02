from app.backend_client.queues import OfflineQueue, PendingItem, RetryQueue


def test_retry_queue_schedules_and_pops_ready() -> None:
    queue = RetryQueue()
    item = PendingItem(event_payload={"id": "1"})
    queue.schedule(item, delay_seconds=0)

    ready = queue.pop_ready()
    assert len(ready) == 1
    assert ready[0].event_payload["id"] == "1"


def test_offline_queue_enqueue_and_pop() -> None:
    offline = OfflineQueue()
    offline.enqueue(PendingItem(event_payload={"id": "x"}))
    assert offline.size() == 1

    items = offline.pop_all()
    assert len(items) == 1
    assert offline.size() == 0
