from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")  # pyright: ignore[reportAttributeAccessIssue]
except AttributeError:
    pass

ROOT = Path(__file__).resolve().parents[1]
AGENT_DIR = ROOT / "agent"
if str(AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(AGENT_DIR))

from plus.ledger import (  # noqa: E402
    compute_stats,
    format_calendar,
    format_resource_snapshot,
    format_summary,
    load_calendar,
    load_records,
    load_resources,
    load_rules,
    upcoming_events,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="MaaLYSK Plus 深空账本 CLI")
    parser.add_argument("--data-dir", default=str(ROOT / "data"), help="数据目录（默认：项目 data/）")
    parser.add_argument("--demo", action="store_true", help="读取 sample_*.json 演示")
    parser.add_argument("--json", action="store_true", help="输出 JSON 统计")
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    if args.demo:
        records_path = data_dir / "sample_gacha_records.json"
        resources_path = data_dir / "sample_resource_history.json"
    else:
        records_path = data_dir / "gacha_records.json"
        resources_path = data_dir / "resource_history.json"

    data = load_records(records_path)
    stats = compute_stats(data, load_rules(data_dir / "gacha_rules.json"))

    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
    else:
        print("=== 抽卡统计 ===")
        print("\n".join(format_summary(stats)))

        resources = load_resources(resources_path)
        snapshots = [item for item in resources.get("snapshots", []) if isinstance(item, dict)]
        if snapshots:
            print("\n=== 最近资源 ===")
            print(format_resource_snapshot(snapshots[-1]))
            if len(snapshots) >= 2:
                previous = snapshots[-2]
                current = snapshots[-1]
                parts = []
                for key, label in (("diamonds", "钻石"), ("tickets", "许愿券"), ("stamina", "体力")):
                    if isinstance(current.get(key), (int, float)) and isinstance(previous.get(key), (int, float)):
                        delta = int(current[key]) - int(previous[key])
                        parts.append(f"{label} {delta:+d}")
                if parts:
                    print("较上次：" + "，".join(parts))

        events = upcoming_events(load_calendar(data_dir / "activity_calendar.json"))
        if events:
            print("\n=== 活动日历 ===")
            print("\n".join(format_calendar(events)))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
