import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from app.core.auth import create_jwt


def main():
    parser = argparse.ArgumentParser(description="Create HS256 JWT for local demo/testing.")
    parser.add_argument("user_id")
    parser.add_argument("--expires-in", type=int, default=3600)
    args = parser.parse_args()

    print(create_jwt(args.user_id, expires_in_seconds=args.expires_in))


if __name__ == "__main__":
    main()
