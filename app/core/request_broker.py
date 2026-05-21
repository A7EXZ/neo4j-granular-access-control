import asyncio
import json
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from app.core.query_executor import QueryExecutor


class RequestBrokerError(RuntimeError):
    """Base error for query execution broker failures."""


class RequestBrokerNotRunning(RequestBrokerError):
    """Raised when a queued backend is used before startup."""


class RequestBrokerOverloaded(RequestBrokerError):
    """Raised when the broker queue has reached the configured limit."""


class RequestBrokerTimeout(RequestBrokerError):
    """Raised when a request was not processed within the configured timeout."""


class RequestBrokerExecutionError(RequestBrokerError):
    """Raised when worker-side Neo4j execution failed."""


@dataclass
class ExecutionResult:
    records: list[dict[str, Any]]
    counters: dict[str, int]
    execution_time_ms: float


class QueryExecutionBroker:
    backend = "base"

    async def start(self):
        return None

    async def stop(self):
        return None

    async def execute(self, query: str, parameters: Dict[str, Any]) -> ExecutionResult:
        raise NotImplementedError

    def status(self) -> Dict[str, Any]:
        return {"backend": self.backend, "running": False}


class DirectQueryExecutionBroker(QueryExecutionBroker):
    backend = "direct"

    def __init__(self, executor: QueryExecutor):
        self.executor = executor
        self._executed = 0

    async def execute(self, query: str, parameters: Dict[str, Any]) -> ExecutionResult:
        records, counters, execution_time_ms = await asyncio.to_thread(
            self.executor.execute,
            query,
            parameters,
        )
        self._executed += 1
        return ExecutionResult(records, counters, execution_time_ms)

    def status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "running": True,
            "executed": self._executed,
            "queued": 0,
        }


class InMemoryQueryExecutionBroker(QueryExecutionBroker):
    backend = "in_memory"

    def __init__(self, executor: QueryExecutor, workers: int = 4, maxsize: int = 1000):
        self.executor = executor
        self.workers = max(1, workers)
        self.maxsize = max(1, maxsize)
        self._queue: Optional[asyncio.Queue] = None
        self._workers: list[asyncio.Task] = []
        self._submitted = 0
        self._completed = 0
        self._failed = 0

    async def start(self):
        if self._queue is not None:
            return
        self._queue = asyncio.Queue(maxsize=self.maxsize)
        self._workers = [
            asyncio.create_task(self._consume(), name=f"query-execution-worker-{i}")
            for i in range(self.workers)
        ]

    async def stop(self):
        if self._queue is None:
            return
        for _ in self._workers:
            await self._queue.put(None)
        await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers = []
        self._queue = None

    async def execute(self, query: str, parameters: Dict[str, Any]) -> ExecutionResult:
        if self._queue is None:
            raise RequestBrokerNotRunning("In-memory request broker is not running")
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        try:
            self._queue.put_nowait((query, parameters, future))
        except asyncio.QueueFull as exc:
            raise RequestBrokerOverloaded("Request broker queue is full") from exc
        self._submitted += 1
        return await future

    def status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "running": self._queue is not None,
            "workers": len(self._workers),
            "queued": 0 if self._queue is None else self._queue.qsize(),
            "max_queue": self.maxsize,
            "submitted": self._submitted,
            "completed": self._completed,
            "failed": self._failed,
        }

    async def _consume(self):
        assert self._queue is not None
        while True:
            item = await self._queue.get()
            try:
                if item is None:
                    return
                query, parameters, future = item
                try:
                    records, counters, execution_time_ms = await asyncio.to_thread(
                        self.executor.execute,
                        query,
                        parameters,
                    )
                    self._completed += 1
                    if not future.done():
                        future.set_result(ExecutionResult(records, counters, execution_time_ms))
                except Exception as exc:  # noqa: BLE001 - worker must report any execution error
                    self._failed += 1
                    if not future.done():
                        future.set_exception(exc)
            finally:
                self._queue.task_done()


class RedisQueryExecutionBroker(QueryExecutionBroker):
    backend = "redis"

    def __init__(
        self,
        url: str,
        queue_name: str,
        executor: QueryExecutor,
        workers: int = 4,
        embedded_workers: bool = True,
        max_queue: int = 10000,
        timeout_seconds: float = 10.0,
        result_ttl_seconds: int = 30,
    ):
        self.url = url
        self.queue_name = queue_name
        self.executor = executor
        self.workers = max(1, workers)
        self.embedded_workers = embedded_workers
        self.max_queue = max(1, max_queue)
        self.timeout_seconds = max(0.1, timeout_seconds)
        self.result_ttl_seconds = max(1, result_ttl_seconds)
        self._redis = None
        self._workers: list[asyncio.Task] = []
        self._running = False
        self._submitted = 0
        self._completed = 0
        self._failed = 0
        self._timed_out = 0
        self._overloaded = 0

    async def start(self):
        if self._redis is not None:
            return
        try:
            import redis.asyncio as redis
        except ImportError as exc:
            raise RuntimeError("Redis request broker requires redis. Install dependencies from requirements.txt") from exc
        self._redis = redis.from_url(self.url, decode_responses=True)
        await self._redis.ping()
        self._running = True
        if self.embedded_workers:
            self._workers = [
                asyncio.create_task(self._consume(worker_id), name=f"redis-query-execution-worker-{worker_id}")
                for worker_id in range(self.workers)
            ]

    async def stop(self):
        self._running = False
        if self._redis:
            if self._workers:
                for _ in self._workers:
                    await self._redis.rpush(self.queue_name, json.dumps({"type": "shutdown"}))
            if self._workers:
                await asyncio.gather(*self._workers, return_exceptions=True)
            await self._redis.aclose()
        self._workers = []
        self._redis = None

    async def execute(self, query: str, parameters: Dict[str, Any]) -> ExecutionResult:
        if not self._redis:
            raise RequestBrokerNotRunning("Redis request broker is not running")

        queue_depth = await self._redis.llen(self.queue_name)
        if queue_depth >= self.max_queue:
            self._overloaded += 1
            raise RequestBrokerOverloaded(
                f"Redis request broker queue is full: {queue_depth}/{self.max_queue}"
            )

        request_id = uuid.uuid4().hex
        reply_queue = f"{self.queue_name}:result:{request_id}"
        job = {
            "type": "execute",
            "request_id": request_id,
            "reply_queue": reply_queue,
            "query": query,
            "parameters": parameters,
        }
        await self._redis.rpush(self.queue_name, json.dumps(job, ensure_ascii=False))
        await self._redis.expire(reply_queue, self.result_ttl_seconds)
        self._submitted += 1

        reply = await self._redis.blpop(reply_queue, timeout=self.timeout_seconds)
        if reply is None:
            self._timed_out += 1
            raise RequestBrokerTimeout(
                f"Redis request broker timed out after {self.timeout_seconds:.1f}s"
            )

        _, payload = reply
        await self._redis.delete(reply_queue)
        result = json.loads(payload)
        if not result.get("ok", False):
            raise RequestBrokerExecutionError(
                f"{result.get('error_type', 'ExecutionError')}: {result.get('error', '')}"
            )
        return ExecutionResult(
            records=result["records"],
            counters=result["counters"],
            execution_time_ms=float(result["execution_time_ms"]),
        )

    def status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "running": self._redis is not None and self._running,
            "queue": self.queue_name,
            "workers": len(self._workers),
            "embedded_workers": self.embedded_workers,
            "max_queue": self.max_queue,
            "timeout_seconds": self.timeout_seconds,
            "submitted": self._submitted,
            "completed": self._completed,
            "failed": self._failed,
            "timed_out": self._timed_out,
            "overloaded": self._overloaded,
        }

    async def _consume(self, worker_id: int):
        assert self._redis is not None
        while self._running:
            item = await self._redis.blpop(self.queue_name, timeout=1)
            if item is None:
                continue
            _, payload = item
            try:
                job = json.loads(payload)
                if job.get("type") == "shutdown":
                    return
                if job.get("type") != "execute":
                    continue
                result = await self._execute_job(job)
                self._completed += 1
            except Exception as exc:  # noqa: BLE001 - failed jobs must be returned to caller
                self._failed += 1
                job = locals().get("job", {})
                result = {
                    "ok": False,
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "worker_id": worker_id,
                }
            reply_queue = job.get("reply_queue")
            if reply_queue:
                await self._redis.rpush(reply_queue, json.dumps(result, ensure_ascii=False))
                await self._redis.expire(reply_queue, self.result_ttl_seconds)

    async def _execute_job(self, job: Dict[str, Any]) -> Dict[str, Any]:
        records, counters, execution_time_ms = await asyncio.to_thread(
            self.executor.execute,
            job["query"],
            job.get("parameters") or {},
        )
        return {
            "ok": True,
            "records": records,
            "counters": counters,
            "execution_time_ms": execution_time_ms,
        }

    async def run_forever(self):
        if not self._redis:
            await self.start()
        if not self._workers:
            self.embedded_workers = True
            self._running = True
            self._workers = [
                asyncio.create_task(self._consume(worker_id), name=f"redis-query-execution-worker-{worker_id}")
                for worker_id in range(self.workers)
            ]
        await asyncio.gather(*self._workers)


def create_request_broker(settings, executor: QueryExecutor) -> QueryExecutionBroker:
    backend = settings.REQUEST_BROKER_BACKEND.strip().lower()
    if backend == "redis":
        return RedisQueryExecutionBroker(
            settings.REQUEST_BROKER_URL,
            settings.REQUEST_BROKER_QUEUE,
            executor,
            workers=settings.REQUEST_BROKER_WORKERS,
            embedded_workers=settings.REQUEST_BROKER_EMBEDDED_WORKERS,
            max_queue=settings.REQUEST_BROKER_MAX_QUEUE,
            timeout_seconds=settings.REQUEST_BROKER_TIMEOUT_SECONDS,
            result_ttl_seconds=settings.REQUEST_BROKER_RESULT_TTL_SECONDS,
        )
    if backend in {"in_memory", "memory"}:
        return InMemoryQueryExecutionBroker(
            executor,
            workers=settings.REQUEST_BROKER_WORKERS,
            maxsize=settings.REQUEST_BROKER_MAX_QUEUE,
        )
    if backend == "direct":
        return DirectQueryExecutionBroker(executor)
    raise ValueError(f"Unsupported REQUEST_BROKER_BACKEND: {settings.REQUEST_BROKER_BACKEND}")
