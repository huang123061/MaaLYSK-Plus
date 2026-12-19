"""Pure-Python data layer for MaaLYSK Plus.

This module deliberately has no MaaFramework / loguru dependency so that it can
be used by the agent, the CLI tools and unit tests alike.

Data lives in the project's ``data/`` directory (override with the
``MAALYSK_PLUS_DATA_DIR`` environment variable):

- ``gacha_records.json``    : pull history (one entry per pull)
- ``resource_history.json`` : snapshots of diamonds / tickets / stamina
- ``gacha_rules.json``      : pity rules (defaults: 70 / 10)
- ``activity_calendar.json``: user-maintained event calendar
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterable

DEFAULT_RULES: dict[str, int] = {"pity5": 70, "pity4": 10}

RECORDS_FILE = "gacha_records.json"
RESOURCES_FILE = "resource_history.json"
RULES_FILE = "gacha_rules.json"
CALENDAR_FILE = "activity_calendar.json"
OCR_CONFIG_FILE = "ocr_config.json"

_RARITY_CN = {"三": 3, "四": 4, "五": 5}
_DATE_RE = re.compile(
    r"\d{4}[-/]\d{1,2}[-/]\d{1,2}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?"
    r"|\d{1,2}[-/]\d{1,2}[-/]\d{4}(?:[ T]\d{1,2}:\d{2}(?::\d{2})?)?"
)
_RARITY_RE = re.compile(r"(?:([345])\s*(?:星|-\s*Star|Star)|([三四五])星)", re.IGNORECASE)

_TIME_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y/%m/%d",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M",
    "%m/%d/%Y",
)


# ---------------------------------------------------------------------------
# paths / JSON helpers
# ---------------------------------------------------------------------------


def data_dir() -> Path:
    """Return the directory where Plus data files live."""

    env = os.environ.get("MAALYSK_PLUS_DATA_DIR", "").strip()
    if env:
        return Path(env).expanduser().resolve()
    # agent/plus/ledger.py -> <project>/data
    return Path(__file__).resolve().parents[2] / "data"


def _read_json(path: Path, default: Any) -> Any:
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(tmp, path)


def load_records(path: Path | None = None) -> dict[str, Any]:
    target = path or (data_dir() / RECORDS_FILE)
    data = _read_json(target, {"version": 1, "records": []})
    if not isinstance(data, dict):
        data = {"version": 1, "records": []}
    if not isinstance(data.get("records"), list):
        data["records"] = []
    data.setdefault("version", 1)
    return data


def save_records(data: dict[str, Any], path: Path | None = None) -> None:
    _write_json(path or (data_dir() / RECORDS_FILE), data)


def load_ocr_config(path: Path | None = None) -> dict[str, Any]:
    target = path or (data_dir() / OCR_CONFIG_FILE)
    raw = _read_json(target, {})
    return raw if isinstance(raw, dict) else {}


def load_rules(path: Path | None = None) -> dict[str, int]:
    target = path or (data_dir() / RULES_FILE)
    raw = _read_json(target, {})
    rules = dict(DEFAULT_RULES)
    if isinstance(raw, dict):
        for key in ("pity5", "pity4"):
            value = raw.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0:
                rules[key] = int(value)
    return rules


def load_resources(path: Path | None = None) -> dict[str, Any]:
    target = path or (data_dir() / RESOURCES_FILE)
    data = _read_json(target, {"version": 1, "snapshots": []})
    if not isinstance(data, dict):
        data = {"version": 1, "snapshots": []}
    if not isinstance(data.get("snapshots"), list):
        data["snapshots"] = []
    data.setdefault("version", 1)
    return data


def add_resource_snapshot(snapshot: dict[str, Any], path: Path | None = None) -> tuple[bool, dict[str, Any]]:
    """Append a resource snapshot, skipping an exact duplicate."""

    data = load_resources(path)
    snapshots = data["snapshots"]
    normalized = {k: v for k, v in snapshot.items() if v is not None}
    if not normalized:
        return False, data
    if any(_same_snapshot(old, normalized) for old in snapshots if isinstance(old, dict)):
        return False, data
    snapshots.append(normalized)
    _write_json(path or (data_dir() / RESOURCES_FILE), data)
    return True, data


def _same_snapshot(old: dict[str, Any], new: dict[str, Any]) -> bool:
    for key in ("time", "diamonds", "tickets", "stamina"):
        if key in new and old.get(key) != new.get(key):
            return False
    return True


# ---------------------------------------------------------------------------
# gacha records
# ---------------------------------------------------------------------------


def _as_int(value: Any, default: int) -> int:
    try:
        if isinstance(value, bool):
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def normalize_record(raw: dict[str, Any], *, banner: str = "", default_time: str = "") -> dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None
    name = str(raw.get("name", "")).strip()
    if not name:
        return None
    rarity = _as_int(raw.get("rarity"), 3)
    if rarity not in (3, 4, 5):
        rarity = 3
    record_banner = str(raw.get("banner") or banner or "未分类").strip() or "未分类"
    record_time = str(raw.get("time") or default_time or "").strip()
    record = {
        "time": record_time,
        "banner": record_banner,
        "name": name,
        "rarity": rarity,
    }
    raw_text = raw.get("raw")
    if isinstance(raw_text, str) and raw_text.strip():
        record["raw"] = raw_text.strip()
    return record


def record_key(record: dict[str, Any]) -> tuple[Any, ...]:
    return (
        record.get("time", ""),
        record.get("banner", ""),
        record.get("name", ""),
        _as_int(record.get("rarity"), 3),
        record.get("raw", ""),
    )


def add_records(
    data: dict[str, Any],
    new_records: Iterable[dict[str, Any]],
    *,
    banner: str = "",
) -> tuple[int, int]:
    """Append records to *data* in place. Returns ``(added, skipped)``."""

    records = data.setdefault("records", [])
    if not isinstance(records, list):
        records = []
        data["records"] = records
    seen = {record_key(record) for record in records if isinstance(record, dict)}
    added = 0
    skipped = 0
    for raw in new_records:
        record = normalize_record(raw, banner=banner)
        if record is None:
            continue
        key = record_key(record)
        if key in seen:
            skipped += 1
            continue
        seen.add(key)
        records.append(record)
        added += 1
    return added, skipped


def parse_gacha_line(line: str, *, banner: str = "未分类", default_time: str = "") -> dict[str, Any] | None:
    """Parse one OCR line such as ``2026-12-01 12:00 沈星回·星影守望 5星``."""

    text = (line or "").strip()
    if not text:
        return None

    time_match = _DATE_RE.search(text)
    time_text = time_match.group(0) if time_match else default_time.strip()
    rarity_match = _RARITY_RE.search(text)

    if rarity_match is None and time_match is None:
        return None

    rarity = 3
    if rarity_match is not None:
        if rarity_match.group(1):
            rarity = int(rarity_match.group(1))
        else:
            rarity = _RARITY_CN[rarity_match.group(2)]

    name = text
    if time_match is not None:
        name = name.replace(time_match.group(0), " ")
    if rarity_match is not None:
        name = name.replace(rarity_match.group(0), " ")
    name = re.sub(r"[\s|｜·:：\-—]+$", "", name)
    name = name.strip(" \t|｜,，;；")
    name = re.sub(r"\s+", " ", name)

    if not name or name in {"许愿记录", "记录", "抽卡记录"}:
        return None

    return {
        "time": time_text,
        "banner": (banner or "未分类").strip() or "未分类",
        "name": name,
        "rarity": rarity,
        "raw": text,
    }


def parse_gacha_lines(
    lines: Iterable[str],
    *,
    banner: str = "未分类",
    default_time: str = "",
) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for line in lines:
        record = parse_gacha_line(str(line), banner=banner, default_time=default_time)
        if record is not None:
            parsed.append(record)
    return parsed


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    for fmt in _TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _sorted_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    parsed = [(_parse_time(record.get("time")), index, record) for index, record in enumerate(records)]
    if parsed and all(item[0] is not None for item in parsed):
        parsed.sort(key=lambda item: (item[0], item[1]))  # type: ignore[arg-type,return-value]
        return [item[2] for item in parsed]
    return list(records)


def compute_stats(data: dict[str, Any], rules: dict[str, int] | None = None) -> dict[str, Any]:
    effective_rules = {**DEFAULT_RULES, **(rules or {})}
    records = _sorted_records([record for record in data.get("records", []) if isinstance(record, dict)])

    total = len(records)
    rarity_counts = {3: 0, 4: 0, 5: 0}
    by_banner: dict[str, dict[str, Any]] = {}

    for record in records:
        rarity = _as_int(record.get("rarity"), 3)
        if rarity not in (3, 4, 5):
            rarity = 3
        rarity_counts[rarity] += 1

        banner = str(record.get("banner") or "未分类")
        bucket = by_banner.setdefault(
            banner,
            {
                "total": 0,
                "five_star": 0,
                "four_star": 0,
                "pity5": 0,
                "pity4": 0,
                "last_five_star": None,
            },
        )
        bucket["total"] += 1
        if rarity == 5:
            bucket["five_star"] += 1
            bucket["last_five_star"] = {
                "time": record.get("time", ""),
                "name": record.get("name", ""),
            }
            bucket["pity5"] = 0
            bucket["pity4"] = 0
        elif rarity == 4:
            bucket["four_star"] += 1
            bucket["pity5"] += 1
            bucket["pity4"] = 0
        else:
            bucket["pity5"] += 1
            bucket["pity4"] += 1

    for bucket in by_banner.values():
        bucket["remaining5"] = max(0, effective_rules["pity5"] - bucket["pity5"])
        bucket["remaining4"] = max(0, effective_rules["pity4"] - bucket["pity4"])
        bucket["next_is_hard_pity"] = bucket["pity5"] + 1 >= effective_rules["pity5"]

    five_star_count = rarity_counts[5]
    return {
        "total": total,
        "five_star_count": five_star_count,
        "four_star_count": rarity_counts[4],
        "three_star_count": rarity_counts[3],
        "five_star_rate": (five_star_count / total) if total else 0.0,
        "avg_pulls_per_five_star": (total / five_star_count) if five_star_count else 0.0,
        "rules": effective_rules,
        "by_banner": by_banner,
        "max_pity5": max((bucket["pity5"] for bucket in by_banner.values()), default=0),
    }


def format_summary(stats: dict[str, Any]) -> list[str]:
    rules = stats.get("rules", DEFAULT_RULES)
    lines = [
        f"总抽数：{stats.get('total', 0)}",
        f"5星：{stats.get('five_star_count', 0)}（{stats.get('five_star_rate', 0.0):.1%}）",
        f"4星：{stats.get('four_star_count', 0)}",
        f"平均每 5 星：{stats.get('avg_pulls_per_five_star', 0.0):.1f} 抽",
        f"保底规则：5星 {rules.get('pity5', 70)} 抽 / 4星 {rules.get('pity4', 10)} 抽",
    ]
    by_banner = stats.get("by_banner", {})
    if isinstance(by_banner, dict):
        for banner, bucket in sorted(by_banner.items()):
            hard = "下抽必出" if bucket.get("next_is_hard_pity") else "未到保底"
            lines.append(
                f"- {banner}：{bucket.get('total', 0)} 抽，5星 {bucket.get('five_star', 0)}，"
                f"当前垫抽 {bucket.get('pity5', 0)}（距 5 星保底 {bucket.get('remaining5', 0)} 抽，{hard}），"
                f"4星垫抽 {bucket.get('pity4', 0)}"
            )
    return lines


# ---------------------------------------------------------------------------
# resources
# ---------------------------------------------------------------------------

_RESOURCE_PATTERNS: dict[str, tuple[str, ...]] = {
    "diamonds": ("钻石", "晶钻"),
    "tickets": ("极空许愿券", "许愿券", "限定券", "常驻券"),
    "stamina": ("体力",),
}


def parse_resource_text(text: str) -> dict[str, int]:
    """Extract diamond / ticket / stamina numbers from OCR text."""

    source = text or ""
    result: dict[str, int] = {}
    for key, labels in _RESOURCE_PATTERNS.items():
        for label in labels:
            match = re.search(label + r"\s*[:：]?\s*([0-9][0-9,]*)", source)
            if match:
                result[key] = int(match.group(1).replace(",", ""))
                break
    return result


def parse_topbar_resources(text: str) -> dict[str, int]:
    """Parse the top resource bar without text labels.

    The bar order in 恋与深空 is: stamina (``66/170``), coins
    (``602.8K``), diamonds, wish tickets. Example::

        "66/170 602.8K 2405 0" -> stamina=66, diamonds=2405, tickets=0
    """

    source = text or ""
    stamina_match = re.search(r"(\d{1,3})\s*/\s*(\d{1,3})", source)
    stamina = int(stamina_match.group(1)) if stamina_match else None

    rest = source.replace(stamina_match.group(0), " ") if stamina_match else source
    plain: list[int] = []
    scaled: list[int] = []
    for match in re.finditer(r"(\d[\d,]*(?:\.\d+)?)\s*([KkMm]?)", rest):
        value = float(match.group(1).replace(",", ""))
        suffix = match.group(2).lower()
        if suffix == "k":
            value *= 1_000
        elif suffix == "m":
            value *= 1_000_000
        (scaled if suffix else plain).append(int(round(value)))

    result: dict[str, int] = {}
    if stamina is not None:
        result["stamina"] = stamina
    # Coins are usually rendered as "602.8K" and excluded from ``plain``.
    if len(plain) >= 3:
        # coins, diamonds, tickets
        result["diamonds"] = plain[1]
        result["tickets"] = plain[2]
    elif len(plain) == 2:
        result["diamonds"] = plain[0]
        result["tickets"] = plain[1]
    elif len(plain) == 1:
        result["diamonds"] = plain[0]
    return result


def format_resource_snapshot(snapshot: dict[str, Any]) -> str:
    parts: list[str] = []
    if "diamonds" in snapshot:
        parts.append(f"钻石 {snapshot['diamonds']}")
    if "tickets" in snapshot:
        parts.append(f"许愿券 {snapshot['tickets']}")
    if "stamina" in snapshot:
        parts.append(f"体力 {snapshot['stamina']}")
    return "，".join(parts) if parts else "（未识别到数值）"


# ---------------------------------------------------------------------------
# activity calendar
# ---------------------------------------------------------------------------


def _parse_date(value: Any) -> date | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def load_calendar(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or (data_dir() / CALENDAR_FILE)
    data = _read_json(target, {"events": []})
    events = data.get("events", []) if isinstance(data, dict) else []
    if not isinstance(events, list):
        return []
    return [event for event in events if isinstance(event, dict)]


def upcoming_events(events: Iterable[dict[str, Any]], today: date | None = None) -> list[dict[str, Any]]:
    today = today or date.today()
    result: list[dict[str, Any]] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        start = _parse_date(event.get("start"))
        if start is None:
            continue
        end = _parse_date(event.get("end")) or start
        if end < today:
            continue
        status = "active" if start <= today <= end else "upcoming"
        result.append(
            {
                **event,
                "status": status,
                "days_left": (end - today).days,
                "days_until": (start - today).days,
            }
        )
    result.sort(key=lambda item: str(item.get("start", "9999")))
    return result


def format_calendar(events: Iterable[dict[str, Any]]) -> list[str]:
    lines: list[str] = []
    for event in events:
        name = event.get("name", "未命名活动")
        if event.get("status") == "active":
            lines.append(f"- {name}：进行中，还剩 {event.get('days_left', 0)} 天（到 {event.get('end', '?')}）")
        else:
            lines.append(f"- {name}：{event.get('days_until', 0)} 天后开始（{event.get('start', '?')} ~ {event.get('end', '?')}）")
    return lines
