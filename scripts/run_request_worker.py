import argparse
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.config import settings  # noqa: E402
from app.core.query_executor import QueryExecutor  # noqa: E402
from app.core.request_broker import RedisQueryExecutionBroker  # noqa: E402


async def main():
    parser = argparse.ArgumentParser(description="Run Redis-backed Neo4j query execution workers.")
    parser.add_argument("--url", default=settings.REQUEST_BROKER_URL)
    parser.add_argument("--queue", default=settings.REQUEST_BROKER_QUEUE)
    parser.add_argument("--workers", type=int, default=settings.REQUEST_BROKER_WORKERS)
    parser.add_argument("--result-ttl", type=int, default=settings.REQUEST_BROKER_RESULT_TTL_SECONDS)
    args = parser.parse_args()

    executor = QueryExecutor(settings)
    broker = RedisQueryExecutionBroker(
        url=args.url,
        queue_name=args.queue,
        executor=executor,
        workers=args.workers,
        embedded_workers=True,
        result_ttl_seconds=args.result_ttl,
    )
    print(f"Consuming Redis request queue {args.queue}; workers={args.workers}")
    try:
        await broker.start()
        while True:
            await asyncio.sleep(3600)
    finally:
        await broker.stop()
        executor.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
