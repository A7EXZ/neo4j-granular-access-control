import asyncio

from app.core.event_broker import InMemoryEventBroker


def test_in_memory_broker_writes_events_asynchronously():
    events = []
    broker = InMemoryEventBroker(events.append)

    async def scenario():
        await broker.start()
        result = await broker.publish({"user_id": "alice_it", "decision": "allow"})
        await broker._queue.join()
        await broker.stop()
        return result

    result = asyncio.run(scenario())

    assert result.queued is True
    assert events == [{"user_id": "alice_it", "decision": "allow"}]
    assert broker.status()["processed"] == 1


def test_in_memory_broker_falls_back_to_sync_write_before_start():
    events = []
    broker = InMemoryEventBroker(events.append)

    result = asyncio.run(broker.publish({"user_id": "boss_ceo"}))

    assert result.queued is False
    assert events == [{"user_id": "boss_ceo"}]
