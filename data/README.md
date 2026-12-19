# data/ — MaaLYSK Plus 深空账本

所有文件都是本地 JSON，可手动编辑。`dashboard.html` 是纯前端页面，不联网。

| 文件 | 说明 |
| --- | --- |
| `gacha_records.json` | 抽卡记录（真实数据，初始为空） |
| `resource_history.json` | 资源快照（真实数据，初始为空） |
| `gacha_rules.json` | 保底规则，默认 `pity5=70`、`pity4=10` |
| `ocr_config.json` | OCR 区域（720×1280 基准）：`gacha_roi`、`resource_roi` |
| `activity_calendar.json` | 活动日历（示例，请改成实际日期） |
| `dashboard.html` | 账本面板 |
| `sample_gacha_records.json` | 抽卡示例（用于 `--demo` 和 dashboard 演示） |
| `sample_resource_history.json` | 资源示例 |
| `screenshots/` | 参考截图（许愿页/许愿记录/顶部资源栏），用于校准 ROI |

## 抽卡记录格式

```json
{
  "version": 1,
  "records": [
    {"time": "2026-12-01 12:00:00", "banner": "限定池", "name": "沈星回·星影守望", "rarity": 5}
  ]
}
```

- `rarity`：3 / 4 / 5。
- `time` 可留空；有时间的记录会按时间排序后计算垫抽。
- 同一 `(time, banner, name, rarity, raw)` 会被视为重复，重复运行导出不会重复写入。

## 资源快照格式

```json
{
  "version": 1,
  "snapshots": [
    {"time": "2026-12-01 12:00:00", "diamonds": 12000, "tickets": 6, "stamina": 120}
  ]
}
```

## 活动日历格式

```json
{
  "events": [
    {"name": "活动名", "start": "2026-12-01", "end": "2026-12-15", "note": "备注"}
  ]
}
```

## 命令行

```sh
python tools/gacha_stats.py --demo
python tools/gacha_stats.py
python tools/serve_dashboard.py
```
