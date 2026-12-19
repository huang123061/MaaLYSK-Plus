# 参考截图（用于 OCR/ROI 校准）

这些是公开攻略页里的游戏界面截图，只用于校准 `data/ocr_config.json` 的 ROI；版权归原作者/游戏方。

| 文件 | 内容 | 来源 |
| --- | --- | --- |
| `wish_page_cn.png` | 许愿页，顶部有「掉落预览 / 许愿记录」标签 | 九游（9game） |
| `wish_history_en.jpg` | 国际服「Wishing history」表格：Type / Name / Time | doyo |
| `topbar_resources.png` | 顶部资源栏：体力 66/170、金币 602.8K、钻石 2405、许愿券 0 | 九游（9game） |

## 校准要点

- 抽卡记录页是表格：`类型 | 名称 | 时间`；国际服写作 `Type | Name | Time`，行格式如 `4-Star X-Ravien: Moonlit Mask 08/01/2025 01:49:26`。
- 默认 `gacha_roi = [0, 220, 720, 900]`，覆盖 720×1280 竖屏的表格区域。
- 默认 `resource_roi = [420, 15, 300, 100]`，覆盖顶部资源栏；解析顺序为 `体力(当前/上限) → 金币 → 钻石 → 许愿券`，金币带 `K/M` 时自动排除。
- 不同分辨率/机型请在 MaaLYSK 调试器里截图后改 `data/ocr_config.json`，或直接改 `assets/resource/base/pipeline/plus_data.json` 里 OCR 节点的 `roi`。
