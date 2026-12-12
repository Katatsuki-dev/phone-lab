# 变更记录

## v0.1.0 — 2026-12-08

首个可交付版本：在本机（红米 K50 至尊版 / 骁龙 8+ Gen1 / 未 root / Debian proot）从零跑通。

### 能力
- `pl-mem`：会话记忆索引（SQLite FTS5）。中文逐字入索引，2 字词与整句问法都能命中。
- `pl-img`：走手机 NPU 后端的出图与超分（A1111 兼容口）。
- `pl-vpipe`：媒体流水线——VPU 转码 / 抽帧 / 语音转写 / 调超分。

### 实测（本机，2026-12-08）
- 索引：36331 条消息 / 489 个会话文件，建库 10 秒级。
- 出图：512×512 · 30 步 **10.7–12.9 秒/张**（NPU，App 进程 CPU <1%）。
- 超分：512×768 → 2048×3072 **6.6 秒**。
- 转写：180 秒音频 **24.5 秒**，中文 CER 0.82%。
- 转码：**5.4× 实时**（109 秒片 23 秒）。

### 修复
- 中文检索：此前 FTS5 trigram 把整句当短语、2 字词无法命中（20 条对照里 18 条为空），改为中文逐字入索引 + 短语查询。

### 验收
- 干净克隆 → `bash install.sh && bash selftest.sh` 全绿（EXIT=0），日志见 `docs/quickstart.md` 末尾。

## v0.2.0 — 2026-12-08

### 新增
- `bin/scratch.py`：草稿纸（`note` 即时写、`close` 落结论并归档），数据目录 `$PLAB_DATA`
- `bin/insight.py`：洞察→规则（`add` / `rule` / `list`），规则文件开工必读
- `bin/heartbeat.sh`：本地心跳，查内存/磁盘/进程泄漏/端口，异常才写告警，零模型调用
- `bin/iphonefy.py`：相机质感滤镜（噪点、色差、暗角、JPEG 压缩）
- `docs/memory.md`：四个工具的设计理由与用法

### 自测
- `selftest.sh` 增加 scratch / insight / heartbeat / iphonefy 四段，全部用临时数据目录，不污染用户目录

## v0.3.0 — 2026-12-12

### 新增
- `bin/cdp.py`：**直接对手机浏览器下命令**，不截图、不量坐标。
  走 Chrome DevTools Protocol：`adb forward tcp:19222 localabstract:<browser>_webview_devtools_remote_<pid>`
  → `Runtime.evaluate` 执行 JS。按 CSS 选择器或按文字点击、填受控输入框、读全页文字、CDP 截图。
  子命令：`setup / list / url / text / eval / goto / click / fill / shot`。

### 实测（本机，2026-12-12）
- 小米自带浏览器 `com.android.browser`（WebView 壳，Chrome/122 内核）**调试口默认开着**，
  socket 名 `@browser_webview_devtools_remote_<pid>`，无需安装任何新 APK 即可接管。
- 原本"截图 → 目测坐标 → input tap"的老流程会在横竖屏切换时漂移、点空（曾误点顶掉前台、误开菜单）；
  改走 CDP 后点击与填表变成一行 JS，可控可复算。

### 注意
- App 重启后 socket 里的 pid 会变，`cdp.py setup` 会自己重新找 + 重建转发。
- 浏览器被 `am force-stop` 后调试口随之消失；要长期挂着就别关它，要省内存就关掉、用时再开。
- 只对**同一个 App 内的 WebView 页面**有效；系统级界面（设置、通知栏）仍需无障碍/输入注入。
