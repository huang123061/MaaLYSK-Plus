from __future__ import annotations

import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any

from maa.agent.agent_server import AgentServer
from maa.context import Context
from maa.custom_action import CustomAction

from plus.ledger import (
    add_records,
    add_resource_snapshot,
    compute_stats,
    data_dir,
    format_calendar,
    format_resource_snapshot,
    format_summary,
    load_calendar,
    load_ocr_config,
    load_records,
    load_rules,
    parse_gacha_lines,
    parse_resource_text,
    parse_topbar_resources,
    save_records,
    upcoming_events,
)
from utils import logger
from utils.maa_types import is_hit, ocr_results
from utils.params import parse_params


def _ocr_texts(context: Context, recognition: str, roi: Any = None) -> list[str] | None:
    image = context.tasker.controller.post_screencap().wait().get()
    if image is None:
        logger.error("【深空账本】截图失败，无法识别")
        return None
    override = None
    if isinstance(roi, (list, tuple)) and len(roi) == 4:
        override = {recognition: {"recognition": {"param": {"roi": list(roi)}}}}
    detail = context.run_recognition(recognition, image, override)
    if not is_hit(detail):
        logger.info("【深空账本】识别节点 %s 未命中", recognition)
        return []
    return [getattr(result, "text", "") for result in ocr_results(detail)]


@AgentServer.custom_action("GachaExport")
class GachaExport(CustomAction):
    """OCR the current wish-history page and append pulls to gacha_records.json.

    Run it while the game is on the wish-history page. The action does not
    navigate by itself, which keeps it safe to try on any screen.
    """

    def run(self, context: Context, argv: CustomAction.RunArg) -> CustomAction.RunResult:
        try:
            params = parse_params(argv.custom_action_param)
        except ValueError as error:
            logger.error("【深空账本】GachaExport 参数无效：%s", error)
            return CustomAction.RunResult(success=False)

        recognition = str(params.get("recognition") or "账本_OCR")
        banner = str(params.get("banner") or "未分类")
        file_value = params.get("file")
        path = Path(str(file_value)).expanduser() if file_value else None

        roi = params.get("roi") or load_ocr_config().get("gacha_roi")
        texts = _ocr_texts(context, recognition, roi)
        if texts is None:
            return CustomAction.RunResult(success=False)
        if not texts:
            logger.info("【深空账本】未识别到文字，请确认已打开许愿记录页面")
            return CustomAction.RunResult(success=True)

        records = parse_gacha_lines(texts, banner=banner)
        if not records:
            logger.info("【深空账本】当前画面没有解析到抽卡记录（可手动编辑 data/gacha_records.json）")
            return CustomAction.RunResult(success=True)

        data = load_records(path)
        added, skipped = add_records(data, records)
        save_records(data, path)

        stats = compute_stats(data, load_rules())
        logger.info("【深空账本】抽卡记录新增 %d 条，跳过重复 %d 条", added, skipped)
        for line in format_summary(stats):
            logger.info("【深空账本】%s", line)
        return CustomAction.RunResult(success=True)


@AgentServer.custom_action("ResourceSnapshot")
class ResourceSnapshot(CustomAction):
    """OCR diamonds / tickets / stamina from the current screen and store a snapshot."""

    def run(self, context: Context, argv: CustomAction.RunArg) -> CustomAction.RunResult:
        try:
            params = parse_params(argv.custom_action_param)
        except ValueError as error:
            logger.error("【深空账本】ResourceSnapshot 参数无效：%s", error)
            return CustomAction.RunResult(success=False)

        recognition = str(params.get("recognition") or "账本_资源OCR")
        file_value = params.get("file")
        path = Path(str(file_value)).expanduser() if file_value else None

        manual = params.get("manual")
        if isinstance(manual, dict):
            values = {key: int(value) for key, value in manual.items() if isinstance(value, (int, float))}
            raw_text = ""
        else:
            roi = params.get("roi") or load_ocr_config().get("resource_roi")
            texts = _ocr_texts(context, recognition, roi)
            if texts is None:
                return CustomAction.RunResult(success=False)
            raw_text = "\n".join(text for text in texts if text)
            values = parse_resource_text(raw_text)
            if not values:
                values = parse_topbar_resources(raw_text)
            if not values:
                logger.info("【深空账本】未识别到 钻石/券/体力，请检查页面或调整 ROI")
                return CustomAction.RunResult(success=True)

        snapshot: dict[str, Any] = {
            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            **values,
        }
        if raw_text:
            snapshot["raw"] = raw_text[:500]

        added, _ = add_resource_snapshot(snapshot, path)
        if added:
            logger.info("【深空账本】资源快照已记录：%s", format_resource_snapshot(snapshot))
        else:
            logger.info("【深空账本】资源快照与上一条相同，已跳过")
        return CustomAction.RunResult(success=True)


@AgentServer.custom_action("GachaSummary")
class GachaSummary(CustomAction):
    """Print the local ledger summary and upcoming calendar events to the log."""

    def run(self, context: Context, argv: CustomAction.RunArg) -> CustomAction.RunResult:
        try:
            params = parse_params(argv.custom_action_param)
        except ValueError as error:
            logger.error("【深空账本】GachaSummary 参数无效：%s", error)
            return CustomAction.RunResult(success=False)

        file_value = params.get("file")
        path = Path(str(file_value)).expanduser() if file_value else None
        data = load_records(path)
        stats = compute_stats(data, load_rules())
        for line in format_summary(stats):
            logger.info("【深空账本】%s", line)

        events = upcoming_events(load_calendar())
        if events:
            logger.info("【深空账本】活动日历：")
            for line in format_calendar(events[:8]):
                logger.info("【深空账本】%s", line)
        else:
            logger.info("【深空账本】活动日历为空（编辑 data/activity_calendar.json 添加）")
        return CustomAction.RunResult(success=True)


@AgentServer.custom_action("OpenDashboard")
class OpenDashboard(CustomAction):
    """Open the local dashboard HTML in the default browser (PC)."""

    def run(self, context: Context, argv: CustomAction.RunArg) -> CustomAction.RunResult:
        try:
            params = parse_params(argv.custom_action_param)
        except ValueError as error:
            logger.error("【深空账本】OpenDashboard 参数无效：%s", error)
            return CustomAction.RunResult(success=False)

        file_value = params.get("file")
        path = Path(str(file_value)).expanduser() if file_value else (data_dir() / "dashboard.html")
        if not path.exists():
            logger.info("【深空账本】找不到 %s", path)
            return CustomAction.RunResult(success=False)
        try:
            webbrowser.open(path.resolve().as_uri())
            logger.info("【深空账本】已打开：%s", path)
        except Exception:
            logger.info("【深空账本】请手动打开：%s", path)
        return CustomAction.RunResult(success=True)
