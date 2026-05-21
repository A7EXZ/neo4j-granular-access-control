import asyncio
import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, Optional


AuditSink = Callable[[Dict[str, Any]], None]


@dataclass
class PublishResult:
    backend: str
    queued: bool
    detail: str = ""


class SecurityEventBroker:
    backend = "base"

    async def start(self):
        return None

    async def stop(self):
        return None

    async def publish(self, event: Dict[str, Any]) -> PublishResult:
        raise NotImplementedError

    def status(self) -> Dict[str, Any]:
        return {"backend": self.backend, "running": False}


class InMemoryEventBroker(SecurityEventBroker):
    backend = "in_memory"

    def __init__(self, sink: AuditSink, maxsize: int = 10000):
        self.sink = sink
        self.maxsize = maxsize
        self._queue: Optional[asyncio.Queue] = None
        self._worker: Optional[asyncio.Task] = None
        self._processed = 0
        self._failed = 0

    async def start(self):
        if self._worker:
            return
        self._queue = asyncio.Queue(maxsize=self.maxsize)
        self._worker = asyncio.create_task(self._consume())

    async def stop(self):
        if not self._worker or not self._queue:
            return
        await self._queue.put(None)
        await self._worker
        self._worker = None
        self._queue = None

    async def publish(self, event: Dict[str, Any]) -> PublishResult:
        if not self._queue:
            self.sink(event)
            self._processed += 1
            return PublishResult(self.backend, queued=False, detail="broker is not running; event was written synchronously")
        await self._queue.put(event)
        return PublishResult(self.backend, queued=True)

    def status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "running": self._worker is not None,
            "queued": 0 if not self._queue else self._queue.qsize(),
            "processed": self._processed,
            "failed": self._failed,
            "maxsize": self.maxsize,
        }

    async def _consume(self):
        assert self._queue is not None
        while True:
            event = await self._queue.get()
            try:
                if event is None:
                    return
                self.sink(event)
                self._processed += 1
            except Exception:
                self._failed += 1
            finally:
                self._queue.task_done()


class RedisEventBroker(SecurityEventBroker):
    backend = "redis"

    def __init__(self, url: str, queue_name: str):
        self.url = url
        self.queue_name = queue_name
        self._redis = None
        self._published = 0

    async def start(self):
        try:
            import redis.asyncio as redis
        except ImportError as exc:
            raise RuntimeError("Redis backend requires redis. Install dependencies from requirements.txt") from exc
        self._redis = redis.from_url(self.url, decode_responses=True)
        await self._redis.ping()

    async def stop(self):
        if self._redis:
            await self._redis.aclose()
            self._redis = None

    async def publish(self, event: Dict[str, Any]) -> PublishResult:
        if not self._redis:
            raise RuntimeError("Redis broker is not running")
        await self._redis.rpush(self.queue_name, json.dumps(event, ensure_ascii=False))
        self._published += 1
        return PublishResult(self.backend, queued=True)

    def status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "running": self._redis is not None,
            "queue": self.queue_name,
            "published": self._published,
        }


def create_event_broker(settings, sink: AuditSink) -> SecurityEventBroker:
    backend = settings.EVENT_BROKER_BACKEND.strip().lower()
    if backend == "redis":
        return RedisEventBroker(settings.EVENT_BROKER_URL, settings.EVENT_BROKER_QUEUE)
    if backend in {"in_memory", "memory"}:
        return InMemoryEventBroker(sink, maxsize=settings.EVENT_BROKER_MAXSIZE)
    raise ValueError(f"Unsupported EVENT_BROKER_BACKEND: {settings.EVENT_BROKER_BACKEND}")
