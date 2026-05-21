import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.config import settings
from app.core.audit_logger import AuditLogger


async def main():
    parser = argparse.ArgumentParser(description="Consume security audit events from Redis queue.")
    parser.add_argument("--url", default=settings.EVENT_BROKER_URL)
    parser.add_argument("--queue", default=settings.EVENT_BROKER_QUEUE)
    parser.add_argument("--audit-log", default=settings.AUDIT_LOG_PATH)
    args = parser.parse_args()

    try:
        import redis.asyncio as redis
    except ImportError as exc:
        raise SystemExit("Redis consumer requires redis. Install dependencies from requirements.txt") from exc

    logger = AuditLogger(args.audit_log)
    client = redis.from_url(args.url, decode_responses=True)
    print(f"Consuming Redis queue {args.queue}; writing audit events to {args.audit_log}")
    try:
        while True:
            item = await client.blpop(args.queue, timeout=5)
            if not item:
                continue
            _, payload = item
            logger.log(json.loads(payload))
    finally:
        await client.aclose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Consumer stopped")
