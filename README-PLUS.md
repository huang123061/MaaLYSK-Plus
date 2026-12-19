# MaaLYSK Plus（免费增强版）

> 基于 [Witty36/MaaLYSK](https://github.com/Witty36/MaaLYSK)（MIT）的 fork。
> 目标：保留 MaaLYSK 的自动化执行能力，在**数据层 / 体验层**做增强，而不是重写日常流程。

## 这是什么

- **底座**：MaaLYSK 原有全部任务（日常 / 周常 / 活动 / 剧情 / 家园 / 小游戏 / 月卡 / 兑换码 / 芯核 / 零点……）保持不变。
- **新增**：`深空账本` —— 抽卡记录、保底/垫抽、资源快照、活动日历、本地 dashboard。
- **为什么**：MaaLYSK 解决“帮你点”，Plus 解决“帮你算/帮你看”。不碰内存、不改游戏数据。

## 新增内容

| 新增 | 位置 | 说明 |
| --- | --- | --- |
| 抽卡记录导出（OCR） | `agent/custom/action/plus_data.py` + `assets/resource/tasks/PlusData.json` | 自动尝试进入许愿记录，写入 `data/gacha_records.json`，自动去重；支持 `5星`/`5-Star`、`MM/DD/YYYY` |
| 资源快照（OCR） | 同上 | 顶部资源栏按 `体力→金币→钻石→许愿券` 解析，写入 `data/resource_history.json` |
| 安卓首次引导 | `assets/resource/announcement/PlusFirstRun.md` + `assets/resource/base/pipeline/plus_android.json` | 首启欢迎页 + 「📱 安卓：打开 Shizuku」任务 |
| OCR 参考截图 | `data/screenshots/` | 许愿页/许愿记录/顶部资源栏，用于校准 ROI |
| 账本摘要 | 同上 | 日志里输出总抽数、5 星率、平均出金、各卡池垫抽/保底 |
| 本地 dashboard | `data/dashboard.html` | 纯前端；可加载 JSON、看 KPI/卡池/资源趋势/活动倒计时 |
| 命令行统计 | `tools/gacha_stats.py` | `--demo` 看示例，`--json` 输出 JSON |
| 本地预览服务 | `tools/serve_dashboard.py` | 起 `http://127.0.0.1:8765/dashboard.html`，自动读取 data/ |
| 数据规则/配置 | `data/gacha_rules.json`、`data/ocr_config.json`、`data/activity_calendar.json` | 保底规则、OCR 区域、活动日历都可改 |
| 文档 | `docs/zh_cn/manual/1.6-深空账本.md`、`1.7-安卓一键上手.md`、`docs/en_us/manual/1.6-Deepspace-Ledger.md` | 使用说明 |
| 打包 | `tools/ci/install.py`、`Android/prepare.py` | 把 `data/`、`README-PLUS.md` 打进桌面/安卓包 |
| 测试 | `tests/test_plus_data.py` | 纯 Python 单测（不依赖 MaaFW） |

## 发布 / 给别人的手机用

- 给普通玩家看：[USER-GUIDE.md](./USER-GUIDE.md)（装 APK → 装 Shizuku → 授权 → 运行）
- 给你自己看：[PUBLISH.md](./PUBLISH.md)（Fork 上游 → 覆盖改动 → GitHub Actions 出 APK → 分发）
- 30 天上线计划：[LAUNCH.md](./LAUNCH.md)（出 APK → 内测 → 免费发布 → 卖第一个付费产品）
- 改动文件清单：[CHANGED_FILES.md](./CHANGED_FILES.md) / `MaaLYSK-Plus-changes.zip`

## 快速开始

```sh
# 1) 命令行看示例（不需要装 MaaFW）
python tools/gacha_stats.py --demo

# 2) 本地预览 dashboard
python tools/serve_dashboard.py

# 3) 跑单测
python -m unittest discover -s tests -v
```

在 MaaLYSK GUI 里：任务列表新增预设 **「📊 深空账本（增强）」**，包含：

- 📊 抽卡记录导出
- 📈 资源快照
- 🧮 账本摘要
- 📂 打开深空账本（PC）

## 与 MaaLYSK 的关系 / 许可

- **MaaLYSK**：MIT，可 fork / 修改 / 商用，保留版权与许可声明即可。
- **安卓外壳 MaaFwApp**：AGPL-3.0；如果改安卓壳并分发 APK，需要开源对壳的修改。
- 本 fork 目前只加了 Python 数据层 + pipeline + 数据文件 + 文档，没有改 MaaFwApp 壳。
- 作者在 Release 里提醒“本体免费，请勿有偿购买代下/安装服务”；本 fork 的定位是**免费增强版**，不是卖原版下载。
- 上游更新很快：合并上游时，优先保留 `agent/plus/`、`assets/resource/tasks/PlusData.json`、`assets/resource/base/pipeline/plus_data.json`、`data/`、`tools/gacha_stats.py`、`tools/serve_dashboard.py`、`tests/test_plus_data.py`、`docs/*/manual/1.6-*`、`README-PLUS.md`。

## 后续路线（按优先级）

1. **抽卡 OCR 校准**：已加入自动导航、默认 ROI、参考截图（`data/screenshots/`）；仍需用真实截图微调不同分辨率的 ROI/阈值。
2. **活动日历自动更新**：用云端 JSON 下发活动日期，dashboard 自动倒计时。
3. **多账号/多开**：数据按账号分文件（`gacha_records.<uid>.json`），dashboard 切换账号。
4. **安卓端一键上手**：已加入首启欢迎页 + 「📱 安卓：打开 Shizuku」任务；真正的自动配对/授权需要改 MaaFwApp 壳（当前环境无 JDK/Android SDK，待有构建环境再做）。
5. **订阅/授权/客服**：付费增强层（云托管、自动更新、售后群），基础功能保持免费。

## 已知限制（MVP）

- OCR 识别受分辨率/字体/页面影响；识别失败时手动编辑 `data/gacha_records.json` 或调整 `data/ocr_config.json` 的 ROI。
- 保底只做“距上次 5 星后的抽数”，不处理大保底/定轨/50-50 等复杂规则。
- 抽卡导出会**尝试**自动导航到许愿记录；不同分辨率/弹窗下可能失败，失败时手动打开许愿记录页再运行即可。
- 安卓端仍是 Shizuku/root 方案；「打开 Shizuku」任务只负责拉起 Shizuku，无线调试配对/授权仍需按 Shizuku 提示操作。
- `dashboard.html` 在 `file://` 下不能自动 fetch，需点“加载 JSON”或通过 `serve_dashboard.py` 打开。

## 许可

- 本 fork 新增代码沿用上游 **MIT**（见 `LICENSE`）。
- 上游项目：<https://github.com/Witty36/MaaLYSK>
- 安卓壳：<https://github.com/Aliothmoon/MaaFwApp>（AGPL-3.0）
