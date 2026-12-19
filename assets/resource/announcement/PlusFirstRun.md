# MaaLYSK Plus · 深空账本

欢迎使用 MaaLYSK Plus（免费增强版）。原有日常/周常/活动任务不变，新增「深空账本」数据层：

- 📊 **抽卡记录导出**：自动尝试进入「许愿记录」，OCR 表格写入 `data/gacha_records.json`（去重）。
- 📈 **资源快照**：OCR 顶部资源栏，写入 `data/resource_history.json`。
- 🧮 **账本摘要**：日志输出抽卡统计、保底进度、活动日历。
- 📂 **打开深空账本**：PC 打开 `data/dashboard.html`。

## 安卓首次使用（3 步）

1. 任务列表运行「📱 安卓：打开 Shizuku」（或手动打开 Shizuku）。
2. 在 Shizuku 中通过「无线调试」启动服务，并给 MaaLYSK 授权。
3. 回到 MaaLYSK，选择 Shizuku 提权，等待连接；然后运行「📊 抽卡记录导出」/「📈 资源快照」。

> 详细说明见 `docs/zh_cn/manual/1.6-深空账本.md` 与 `1.7-安卓一键上手.md`。
