# quickstart · 从零到第一次跑出结果

全部命令都可以直接复制。默认你在仓库根目录（`cd /root/phone-lab`）。
没有 `~/.local/bin` 在 PATH 里也没关系 —— 下面每一步都给了「走仓库脚本」的等价写法。

---

## 0. 前提

- Linux（或在 Android 上跑的 proot/Debian）
- 有 `python3`、`ffmpeg`、`zstd`、`adb`；Python 只用标准库，不用 pip
- 手机已 `adb connect`（出图/转写才需要，只做记忆索引可以跳过）

先确认一下：

```bash
cd /root/phone-lab
python3 -V && ffmpeg -version | head -1 && zstd -V && adb devices
```

## 1. 安装（一条命令）

```bash
bash install.sh
```

它会做四件事：检查依赖 → 没有 `config.env` 就从 example 复制一份 → 把 `pl-mem / pl-img / pl-vpipe` 链到 `~/.local/bin` → 建索引库。

如果最后一行提示 `PATH 请把 ~/.local/bin 加进 PATH`，加一下：

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc && . ~/.bashrc
```

> 不想改 PATH 也行，后面所有 `pl-xxx` 都换成 `python3 bin/mem.py` / `python3 bin/img.py` / `bash bin/vpipe.sh`，
> 并且先 `. ./config.env` 把变量加载进当前 shell。

## 2. 配置（只有出图/转写才需要动）

```bash
$EDITOR config.env
```

| 变量 | 什么时候要改 |
|---|---|
| `PL_SERIAL` | adb 序列号，`adb devices` 里那一列 |
| `PL_SESSIONS` | 会话文件目录，默认 `~/.dsh/sessions` |
| `PL_MEMDB` | 索引库路径，默认 `~/.dsh/mem/phone-lab.sqlite` |
| `PL_TXT2IMG` / `PL_TOKEN` | 出图服务地址 + 令牌（没令牌就留空） |
| `PL_LOCAL` | Local Dream 地址，超分用 |
| `PL_ASR` / `PL_SHRINK` | 转写脚本 / 转码脚本路径，没有就留空 |

改完生效：

```bash
. ./config.env
```

## 3. 自测（先确认底座是活的）

```bash
bash selftest.sh
```

看到 `自测全绿 ✅` 再继续。红项会直接告诉你缺什么（依赖、`PL_ASR`、adb 设备）。

## 4. 第一次出图

```bash
cd /root/phone-lab
pl-img gen "a red apple on a wooden table, soft light" --size 512 --steps 20 -o ./out
```

输出是 JSON，认三个字段：`file`（存哪了）、`seconds`（耗时）、`model`（用的哪个模型）。
机器上大约 9 秒一张。

看模型列表 / 放大一张已有图：

```bash
pl-img models
pl-img up ./out/pl-xxxx.png
```

## 5. 第一次检索

先建索引（第一次会慢，之后是增量的）：

```bash
pl-mem build
pl-mem stats
```

然后搜：

```bash
pl-mem search "草稿纸" -k 5
pl-mem search "草稿纸" -k 5 -r 我       # 只看自己说的
pl-mem latest -n 10                      # 最近十条
```

中文直接搜，不用分词、不用空格。

## 6. 媒体流水线

```bash
pl-vpipe status                # 后端 + adb 体检
pl-vpipe frames in.mp4 ./frames # 2fps 抽帧，缩到 320 宽
pl-vpipe asr ./a.wav 4          # 转写，4 线程
pl-vpipe shrink in.mp4 480      # 转 480p（需要 PL_SHRINK）
```

## 7. 一键示例

`examples/` 里两个脚本把上面的最小路径封好了，粘进终端就能跑：

```bash
bash examples/01-gen.sh "a red apple on a wooden table"
bash examples/02-search.sh "草稿纸"
```

---

## 8. 装坏了怎么回滚

- 命令没生效：`ls -l ~/.local/bin/pl-*` 看链接是否指向本仓库；`PATH` 里要有 `~/.local/bin`
- 索引建不动：确认 `PL_SESSIONS` 下有 `*/session*.jsonl.zstd` 这类文件
- 出图 401：`PL_TOKEN` 过期，去 App 里重新复制
- 全部清掉：`rm ~/.local/bin/pl-*` 和删掉索引库文件即可，不动任何原始数据

## 已验收

以下为在本机实际执行 `bash install.sh && bash selftest.sh` 的原样输出（2026-12-08）。

```text
$ bash install.sh
== 1/4 依赖检查
python3                      OK /usr/local/bin/python3
ffmpeg                       OK /usr/bin/ffmpeg
zstd                         OK /usr/bin/zstd
adb                          OK /usr/bin/adb
sqlite FTS5 trigram          OK 3.53.1
== 2/4 配置
config.env                   已存在，保留不动
== 3/4 命令链接
pl-mem / pl-img / pl-vpipe   → /root/.local/bin
PATH                         请把 ~/.local/bin 加进 PATH
== 4/4 存储与索引
索引库                          /root/.dsh/mem/phone-lab.sqlite
安装完成：下一步 bash selftest.sh

$ bash selftest.sh
== mem（会话记忆索引）
  ✓ build                      {"processed_files": 3, "indexed_msgs": 36222, "db": "/root/.dsh/mem/phone-lab.sqlite"}
  ✓ 索引条数               36222 条
  ✓ 中文检索               命中
== img（NPU 出图后端）
  ✓ 模型列表               ["majicmix_v7", "meinahentai_v21"]
== vpipe（媒体流水线）
  ✓ 测试素材               3 秒正弦波
  ✓ asr                        文本前300字: 我。
  ✓ adb 设备                 3 台在线

自测全绿 ✅
```

## 6. 已验收记录（干净克隆实测）

```bash
git clone https://github.com/Katatsuki-dev/phone-lab /tmp/pl-clean
cd /tmp/pl-clean && bash install.sh && cp <本机>/.config.env . && bash selftest.sh
```

```
== mem（会话记忆索引）
  ✓ build          {"processed_files": 3, "indexed_msgs": 36243}
  ✓ 索引条数       36243 条
  ✓ 中文检索       命中
== img（NPU 出图后端）
  ✓ 模型列表       ["majicmix_v7", "meinahentai_v21"]
== vpipe（媒体流水线）
  ✓ 测试素材       3 秒正弦波
  ✓ asr            正常输出
  ✓ adb 设备       3 台在线
自测全绿 ✅
```
