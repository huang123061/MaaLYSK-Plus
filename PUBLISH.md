# 把 MaaLYSK Plus 发到别人手机上（一步一步）

## 方案：Fork 上游 + 覆盖改动 + GitHub Actions 出 APK（推荐）

不用自己装 Android SDK/JDK；GitHub 的免费构建机帮你出包。

### 0. 准备

- GitHub 账号
- 安装 GitHub Desktop（推荐，省得敲 git 命令）
- 本项目的 `MaaLYSK-Plus-changes.zip`（只含改动文件）
- 本项目的 `MaaLYSK-Plus/`（完整快照，用来对照/参考）

### 1. Fork 上游

打开 <https://github.com/Witty36/MaaLYSK> → 右上角 **Fork** → 创建你自己的仓库（例如 `MaaLYSK-Plus`）。

> 为什么 fork：上游带 `assets/MaaCommonAssets` 子模块和 `.github/workflows`，CI 才能自动下载 OCR 模型并出包。

### 2. 把改动放到 fork

1. 用 GitHub Desktop 克隆你的 fork 到本地。
2. 把 `MaaLYSK-Plus-changes.zip` 解压，**覆盖**到克隆目录（保留 `.git` 和 `assets/MaaCommonAssets` 子模块目录）。
3. GitHub Desktop 会列出改动 → 填写 Commit → **Push origin**。

> 也可以 GitHub 网页手动上传这些文件；`.github` 不用动，workflow 来自上游 fork。
> 改动文件清单见 `CHANGED_FILES.md`。

### 3. 触发构建

GitHub 仓库 → **Actions** → 左侧 **Android APK (MaaFwApp)** → **Run workflow**：

- Branch: `main`
- assemble: `debug`
- agent_core_tag: 留空
- 点 **Run workflow**，等 10–30 分钟。

完成后点开这次 run → 页面底部 **Artifacts** → 下载：

- `MaaLYSK-android-arm64`（手机）
- `MaaLYSK-android-x64`（模拟器）

解压后得到 `MaaLYSK-android-arm64-ci.xxx-xxxx.apk`。

> debug 包：包名 `com.aliothmoon.maafw.maalysk.ci`，名称“MaaLYSK · CI”，可安装、可测试；不能覆盖正式包。先拿它验证流程，正式发布再配置签名。

### 4. 发到别人手机

1. 先用自己的手机/小号装一遍，确认能启动、任务能跑。
2. 把 APK + `USER-GUIDE.md` 发到 QQ 群/网盘/小红书（先别在官方账号下宣传）。
3. 对方按 `USER-GUIDE.md`：装 APK → 装 Shizuku → 授权 → 选「📊 深空账本（增强）」→ 运行。

### 5. 以后要正式包（可选）

1. 生成 keystore（需要 JDK）：
   ```sh
   keytool -genkey -v -keystore maalysk-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias maalysk
   ```
2. 转 Base64（PowerShell）：
   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("maalysk-release.jks"))
   ```
3. GitHub 仓库 → Settings → Secrets and variables → Actions → New repository secret，添加：
   - `KEYSTORE_BASE64`
   - `KEYSTORE_PASSWORD`
   - `KEY_ALIAS`
   - `KEY_PASSWORD`
4. 推一个 tag（例如 `v0.4.9-plus.1`）触发 `install` workflow（构建桌面 + Android + 发布 Release）。
   或 Actions → Android APK → Run workflow → assemble=release（注意：手动 release 仍是 `.ci` 包；正式包要 tag 触发 `install.yml`）。

### 常见问题

- **构建失败**：看 Actions 日志；最常见是 `assets/MaaCommonAssets` 子模块没拉到（确认是 fork 自上游，不是新建空仓库）。
- **APK 装不上**：Android < 9、架构不对（arm64 vs x64）、或签名冲突（先卸载旧包）。
- **改了代码**：push 后重新 Run workflow。
