from __future__ import annotations

import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent"))

from plus.ledger import (  # noqa: E402
    add_records,
    add_resource_snapshot,
    compute_stats,
    format_summary,
    load_records,
    load_rules,
    parse_gacha_line,
    parse_gacha_lines,
    parse_resource_text,
    parse_topbar_resources,
    save_records,
    upcoming_events,
)


class GachaParsingTests(unittest.TestCase):
    def test_parse_line_with_time_and_rarity(self) -> None:
        record = parse_gacha_line("2026-12-01 12:00 沈星回·星影守望 5星", banner="限定池")
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["time"], "2026-12-01 12:00")
        self.assertEqual(record["banner"], "限定池")
        self.assertEqual(record["name"], "沈星回·星影守望")
        self.assertEqual(record["rarity"], 5)

    def test_parse_line_without_time(self) -> None:
        record = parse_gacha_line("黎深·寂夜花述 4星", banner="常驻池")
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["name"], "黎深·寂夜花述")
        self.assertEqual(record["rarity"], 4)
        self.assertEqual(record["time"], "")

    def test_parse_lines_skips_headers(self) -> None:
        records = parse_gacha_lines(["许愿记录", "2026-12-01 12:00 星砂 3星"], banner="限定池")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["name"], "星砂")

    def test_parse_english_record_line(self) -> None:
        record = parse_gacha_line("4-Star X-Ravien: Moonlit Mask 08/01/2025 01:49:26", banner="限定池")
        self.assertIsNotNone(record)
        assert record is not None
        self.assertEqual(record["rarity"], 4)
        self.assertEqual(record["name"], "X-Ravien: Moonlit Mask")
        self.assertEqual(record["time"], "08/01/2025 01:49:26")


class StatsTests(unittest.TestCase):
    def test_add_records_dedupes(self) -> None:
        data = {"version": 1, "records": []}
        first = [{"time": "2026-12-01 12:00", "banner": "限定池", "name": "星砂", "rarity": 3}]
        self.assertEqual(add_records(data, first), (1, 0))
        self.assertEqual(add_records(data, first), (0, 1))
        self.assertEqual(len(data["records"]), 1)

    def test_stats_and_pity(self) -> None:
        data = {
            "version": 1,
            "records": [
                {"time": "2026-12-01 12:00:00", "banner": "限定池", "name": "A", "rarity": 5},
                {"time": "2026-12-01 12:00:01", "banner": "限定池", "name": "B", "rarity": 3},
                {"time": "2026-12-01 12:00:02", "banner": "限定池", "name": "C", "rarity": 4},
                {"time": "2026-12-01 12:00:03", "banner": "限定池", "name": "D", "rarity": 3},
            ],
        }
        stats = compute_stats(data, {"pity5": 70, "pity4": 10})
        self.assertEqual(stats["total"], 4)
        self.assertEqual(stats["five_star_count"], 1)
        self.assertEqual(stats["four_star_count"], 1)
        bucket = stats["by_banner"]["限定池"]
        self.assertEqual(bucket["pity5"], 3)
        self.assertEqual(bucket["pity4"], 1)
        self.assertEqual(bucket["remaining5"], 67)
        self.assertFalse(bucket["next_is_hard_pity"])
        self.assertTrue(any("限定池" in line for line in format_summary(stats)))

    def test_custom_rules(self) -> None:
        data = {"records": [{"time": "2026-12-01", "banner": "x", "name": "n", "rarity": 3}]}
        stats = compute_stats(data, {"pity5": 10, "pity4": 4})
        self.assertEqual(stats["by_banner"]["x"]["remaining5"], 9)
        self.assertEqual(stats["by_banner"]["x"]["remaining4"], 3)

    def test_roundtrip_records(self) -> None:
        path = ROOT / "tests" / "_tmp_gacha_records.json"
        rules_path = ROOT / "tests" / "_tmp_gacha_rules.json"
        try:
            data = load_records(path)
            add_records(data, [{"time": "2026-12-01", "banner": "限定池", "name": "A", "rarity": 5}])
            save_records(data, path)
            again = load_records(path)
            self.assertEqual(len(again["records"]), 1)
            rules_path.write_text(json.dumps({"pity5": 50, "pity4": 8}), encoding="utf-8")
            self.assertEqual(load_rules(rules_path), {"pity5": 50, "pity4": 8})
        finally:
            path.unlink(missing_ok=True)
            rules_path.unlink(missing_ok=True)


class ResourceTests(unittest.TestCase):
    def test_parse_resource_text(self) -> None:
        values = parse_resource_text("钻石 12,345\n极空许愿券：6\n体力 120/160")
        self.assertEqual(values["diamonds"], 12345)
        self.assertEqual(values["tickets"], 6)
        self.assertEqual(values["stamina"], 120)

    def test_parse_topbar_resources(self) -> None:
        values = parse_topbar_resources("66/170 602.8K 2405 0")
        self.assertEqual(values["stamina"], 66)
        self.assertEqual(values["diamonds"], 2405)
        self.assertEqual(values["tickets"], 0)

    def test_add_resource_snapshot_skips_duplicate(self) -> None:
        path = ROOT / "tests" / "_tmp_resource_history.json"
        try:
            snapshot = {"time": "2026-12-01 12:00:00", "diamonds": 100, "tickets": 2, "stamina": 50}
            self.assertEqual(add_resource_snapshot(snapshot, path)[0], True)
            self.assertEqual(add_resource_snapshot(snapshot, path)[0], False)
        finally:
            path.unlink(missing_ok=True)


class CalendarTests(unittest.TestCase):
    def test_upcoming_events(self) -> None:
        events = [
            {"name": "进行中", "start": "2026-12-10", "end": "2026-12-25"},
            {"name": "未开始", "start": "2026-12-24", "end": "2027-01-05"},
            {"name": "已结束", "start": "2026-11-01", "end": "2026-11-20"},
        ]
        result = upcoming_events(events, today=date(2026, 12, 19))
        self.assertEqual([item["name"] for item in result], ["进行中", "未开始"])
        self.assertEqual(result[0]["status"], "active")
        self.assertEqual(result[0]["days_left"], 6)
        self.assertEqual(result[1]["status"], "upcoming")
        self.assertEqual(result[1]["days_until"], 5)


if __name__ == "__main__":
    unittest.main()
