import asyncio

import pytest

from app.core.request_broker import (
    DirectQueryExecutionBroker,
    InMemoryQueryExecutionBroker,
    RequestBrokerOverloaded,
)


class FakeExecutor:
    def __init__(self):
        self.calls = []

    def execute(self, query, parameters):
        self.calls.append((query, parameters))
        return [{"value": 1}], {"nodes_created": 0}, 1.25


def test_direct_request_broker_executes_query():
    executor = FakeExecutor()
    broker = DirectQueryExecutionBroker(executor)

    result = asyncio.run(broker.execute("RETURN 1", {"x": 1}))

    assert result.records == [{"value": 1}]
    assert result.counters == {"nodes_created": 0}
    assert result.execution_time_ms == 1.25
    assert executor.calls == [("RETURN 1", {"x": 1})]
    assert broker.status()["executed"] == 1


def test_in_memory_request_broker_queues_execution():
    executor = FakeExecutor()
    broker = InMemoryQueryExecutionBroker(executor, workers=1, maxsize=10)

    async def scenario():
        await broker.start()
        result = await broker.execute("RETURN 1", {})
        status = broker.status()
        await broker.stop()
        return result, status

    result, status = asyncio.run(scenario())

    assert result.records == [{"value": 1}]
    assert executor.calls == [("RETURN 1", {})]
    assert status["submitted"] == 1
    assert status["completed"] == 1


def test_in_memory_request_broker_reports_overload():
    executor = FakeExecutor()
    broker = InMemoryQueryExecutionBroker(executor, workers=1, maxsize=1)

    async def scenario():
        await broker.start()
        assert broker._queue is not None
        await broker._queue.put(("RETURN 1", {}, asyncio.get_running_loop().create_future()))
        with pytest.raises(RequestBrokerOverloaded):
            await broker.execute("RETURN 2", {})
        await broker.stop()

    asyncio.run(scenario())
