# 记忆与自主：四个小工具

phone-lab 的第二块能力不是算力，是**让长任务不塞满上下文、让经验不白丢**。
四个工具各自独立，可以只用一个。

| 工具 | 一句话 | 数据落哪 |
|---|---|---|
| `bin/scratch.py` | 长活的过程写在本地 md，不进上下文；一有结论就记 | `$PLAB_DATA/scratch/`、`conclusions.md` |
| `bin/insight.py` | 洞察必须落成一条可执行规则，否则不算吸收 | `insights.md`、`rules.md` |
| `bin/heartbeat.sh` | 本地自检（内存/磁盘/进程泄漏/端口），不调模型不花钱 | `HEARTBEAT.md`、`log/heartbeat.log` |
| `bin/iphonefy.py` | 给 AI 图加相机缺陷（噪点/色差/暗角/压缩），去掉"渲染味" | 输出到指定路径 |

`PLAB_DATA` 默认 `~/.phone-lab`，配置见 `config.env.example`。

## 为什么这么设计

1. **上下文是稀缺资源**：把过程放进文件，主对话只留结论。实测一个 90 步的任务，
   全部塞进上下文会把每次调用的前缀成本放大十几倍。
2. **洞察不落成规则等于没发生**：想法留在对话里，压缩一次就没了；写成"下次先做 X"
   才会被下次开工读到。
3. **心跳要零成本**：用模型定时自检最贵。本地脚本 30 分钟跑一次，异常才告警，
   正常时只写一行日志。
4. **AI 感来自"太干净"**：真实照片有噪点、色差、暗角、压缩痕迹。补上这些，
   比继续调提示词有效。

## 典型用法

```bash
export PLAB_DATA=~/.phone-lab
python3 bin/scratch.py note "换了底模，出图从 16.8s 降到 10.7s"
python3 bin/insight.py add "缓存目录里的 mp4 带 aac，拿到文件就有音轨"
python3 bin/insight.py rule 1 "Do instead: 取音频先找 App 缓存，别先想录屏"
bash bin/heartbeat.sh                 # 可挂 cron 或任何常驻进程的线程
python3 bin/iphonefy.py in.png -o out.jpg --grain 1.2 --q 68
```

## 与 mem 的关系

`bin/mem.py` 管**检索**（把历史会话建成索引来查），这四个管**沉淀与自检**。
两者不重复：一个负责"翻得到"，一个负责"记得住"。
