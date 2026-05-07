import argparse
import json
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.data_updater import DataUpdater


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--years", type=int, default=15)
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--games", nargs="+", default=["威力彩", "大樂透", "今彩539"])
    return p.parse_args()


def main():
    args = parse_args()
    end = datetime.strptime(args.end, "%Y-%m-%d").date() if args.end else date.today()
    start = datetime.strptime(args.start, "%Y-%m-%d").date() if args.start else date(end.year - args.years, end.month, end.day)
    status = DataUpdater().fetch(args.games, start, end)
    print(json.dumps(status, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
