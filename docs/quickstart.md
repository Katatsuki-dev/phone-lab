# 快速开始（从零到第一次跑出结果）

## 0. 前提

- 一台安卓手机，开了 USB 调试或无线调试（`adb devices` 能看到它）
- 手机上装好：出图用 Nightmare（或任意 A1111 兼容后端）、超分/出图可用 Local Dream
- 手机里已经有一批会话记录（本工具默认读 `~/.dsh/sessions`，别的目录改 `PL_SESSIONS`）

## 1. 装

```bash
bash install.sh
```

它会做四件事：查依赖 → 生成 `config.env` → 把命令链到 `~/.local/bin` → 建索引库目录。

## 2. 填配置

```bash
vi config.env
```

只改三处通常就够：

| 变量 | 填什么 |
|---|---|
| `PL_SERIAL` | `adb devices` 里那串序列号 |
| `PL_TOKEN` | 出图 App「设置 → 高级 → API」里的令牌 |
| `PL_SESSIONS` | 会话文件所在目录（DSH 默认 `~/.dsh/sessions`） |

## 3. 自测

```bash
bash selftest.sh
```

期望看到四块全绿：mem（索引条数 > 0、中文能搜到）、img（能列出模型）、vpipe（asr 有输出）、adb（设备在线）。

## 4. 第一次用

```bash
pl-mem build                          # 建索引
pl-mem search "草稿纸" -k 3            # 检索
pl-img gen "1girl, soft light" --size 512 --steps 24 -o out/
pl-vpipe asr 你的录音.wav
```

## 5. 装坏了怎么回滚

- 命令没生效：`ls -l ~/.local/bin/pl-*` 看链接是否指向本仓库；`PATH` 里要有 `~/.local/bin`
- 索引建不动：确认 `PL_SESSIONS` 下有 `*/session*.jsonl.zstd` 这类文件
- 出图 401：`PL_TOKEN` 过期，去 App 里重新复制
- 全部清掉：`rm ~/.local/bin/pl-*` 和删掉索引库文件即可，不动任何原始数据
