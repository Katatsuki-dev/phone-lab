# phone-lab v0.1

把你手边的一台安卓手机，变成一台**不联网也能干活**的本地 AI 工作站：查历史对话、看懂视频、用 NPU 出图和超分。

> 一台红米 K50 至尊版（骁龙 8+ Gen1 / 12 GB / 未 root / Debian proot）上实测跑通的东西，整理成能给别人的工具包。

> **English summary** — `phone-lab` turns a stock Android phone into a small offline compute backend.
> `pl-mem` builds a full-text index (SQLite FTS5 trigram, Chinese-searchable) over your own session
> logs; `pl-img` drives an A1111-compatible NPU image server for generation and upscaling;
> `pl-vpipe` wraps transcode, frame extraction, ASR and upscaling into one CLI.
> Pure Bash + Python standard library, no daemons, no cloud. Install with `bash install.sh`,
> verify with `bash selftest.sh`, then use the three commands below. MIT licensed.

---

## 它解决什么

| 痛点 | phone-lab 的做法 |
|---|---|
| 聊过的内容记不住、翻不回去 | `pl-mem`：把会话文件建成 SQLite 全文索引（中文按三字子串匹配，能搜） |
| 想让 AI「看视频」，但要先转码/抽帧/听写 | `pl-vpipe`：转码、抽帧、转写一条命令，输出一页提纲 |
| 想出图/放大，但显卡不在手边 | `pl-img`：调手机 NPU 上的出图/超分后端（A1111 兼容口） |

## 三条命令

```bash
# 装（幂等，可反复跑）
bash install.sh && bash selftest.sh

# 1) 记忆：增量建索引 + 中文检索
pl-mem build                      # 建索引（增量）
pl-mem search "关键词" -k 6        # 检索，返回片段 + 出处
pl-mem latest -n 10

# 2) 出图：一条命令一张图，返回 文件/耗时/种子/模型
pl-img gen "1girl, soft light" --size 512 --steps 30 -o out/
pl-img models
pl-img up out/pl-xxx.png

# 3) 媒体：转码 / 抽帧 / 转写 / 超分 / 体检
pl-vpipe asr 录音.wav              # 语音转文字
pl-vpipe shrink 片子.mp4 480       # 借手机 VPU 转码
pl-vpipe frames 片子.mp4 ./frames
pl-vpipe status
```

没把 `~/.local/bin` 加进 PATH 也能用，走仓库脚本即可（详见 `docs/quickstart.md`）：

```bash
. ./config.env && python3 bin/mem.py search "关键词" -k 5
. ./config.env && python3 bin/img.py gen "提示词" --size 512 --steps 20 -o ./out
```

最小可跑示例在 `examples/`：`bash examples/01-gen.sh`、`bash examples/02-search.sh "草稿纸"`。

## 实测数字（2026-12-08，红米 K50 至尊版）

| 能力 | 数字 |
|---|---|
| 会话索引 | 36222 条消息 / 489 个会话文件，库 145.4 MB；全量建库 10 秒级，增量 3 个变动文件约 21 秒 |
| 中文检索 | 毫秒级返回（`search -k 3` 墙钟 0.2 秒内） |
| 出图 512×512 · 30 步 | **10.7–12.9 秒/张**（NPU，App 进程 CPU <1%） |
| 出图 512×512 · 20 步 | **9.2 秒/张**（`majicmix_v7`，本机复测） |
| 可用出图模型 | 2 个（`majicmix_v7`、`meinahentai_v21`） |
| 超分 512×768 → 2048×3072 | **6.6 秒** |
| 语音转写 180 秒音频 | **24.5 秒**，中文 CER 0.82%；10 秒短音频 3.7 秒，RTF ≈ 0.10 |
| 视频 480p 转码 | **5.4× 实时**（109 秒片 23 秒） |

以上每条都能用 `bash selftest.sh` 复现机器状态；selftest 的原始输出贴在 `docs/quickstart.md` 末尾。

## 安装

```bash
git clone <this repo> && cd phone-lab
bash install.sh          # 检查依赖、生成 config.env、链接命令
vi config.env            # 填 adb 序列号、出图令牌
bash selftest.sh         # 逐项自测，全绿即装好
```

依赖：`python3`（≥3.9，内置 sqlite ≥3.34 —— 中文检索靠 FTS5 trigram，低于此版本直接不可用）、`ffmpeg`、`zstd`、`adb`。
出图/超分还需要手机上装好对应 App（Nightmare / Local Dream）并开启它们的 HTTP 接口。

所有配置集中在 `config.env`（从 `config.env.example` 复制）。脚本本身不写死任何个人路径或令牌，一律读环境变量；只有 `config.env` 一处需要改，且它已被 `.gitignore` 排除。
`PL_ASR` / `PL_SHRINK` 留空时，对应的 `pl-vpipe` 子命令会明确报「未配置」并退出，不影响其他功能。

## 设计上的取舍

- **不常驻**：没有守护进程，每次调用起一次就走；手机上内存紧，常驻等于被杀。
- **不联网**：模型、索引、转写全在本地；只有你显式 clone/装依赖时才用到网。
- **不猜**：所有能力都带自测与真实数字，`selftest.sh` 跑不过就是没装好。

## 已知限制

- **出图/超分/转写都依赖手机上的服务端**，App 没起或手机掉线时只有 `pl-mem` 能用；`pl-vpipe status` 是唯一的体检入口。
- GPU 在 proot 里用不了（OpenCL 初始化失败），向量与推理都走 CPU/NPU。
- **索引不增量删除**：会话文件删掉后旧条目仍在库里，要干净重来只能 `pl-mem build --full`（全量重建）。
- **中文检索是 trigram 字面匹配**，精确词/短语靠谱，近义改写仍以 grep 为准。
- **`pl-mem` 只认 DSH 的 `session*.jsonl.zstd` 目录结构**，别的格式要自己改 `bin/mem.py` 的 `build()`。
- 出图/超分依赖 App 的私有接口，App 升级可能改协议；`pl-img up` 报错就先看返回的 JSON。
- 实时公共摄像头（交通路况那类）在部分网络下连不上，属网络问题不是代码问题。
- 脚本面向单机单用户，没有并发控制；两个 `build` 同时跑会互相等锁。
- v0.1 只在 Linux（含 proot 里的 Debian）验证过；macOS 上 ffmpeg/adb 路径与 `sed -i` 行为要另调。

## 许可

MIT。见 `LICENSE`。

## 记忆与自主（v0.2）

四个小工具，让长任务不塞满上下文、让经验不白丢：

- `bin/scratch.py` —— 草稿纸，过程落本地 md，即时写
- `bin/insight.py` —— 洞察必须落成规则
- `bin/heartbeat.sh` —— 本地心跳，零成本自检
- `bin/iphonefy.py` —— 给 AI 图加相机缺陷，去"渲染味"

详见 [docs/memory.md](docs/memory.md)。
