# examples

两个最小示例，粘进终端就能跑（在仓库根目录执行也行，脚本自己会找根目录）。

## 1. 一条出图命令

```bash
bash examples/01-gen.sh "a red apple on a wooden table"
```

可选参数直接写在命令后面；不带参数就用默认提示词。产物落在 `out/`，输出 JSON 里的 `file` 就是路径。

## 2. 一条检索命令

```bash
bash examples/02-search.sh "草稿纸"
```

返回最相关的 5 条，`role` 为 `我` 是你说的、`AI` 是模型说的。索引库不存在时脚本会先建一次。

## 说明

- 两个脚本都会自动 `. ./config.env`，所以不用先手动 export 变量。
- 出图需要手机上的出图服务在线；检索只需要本地索引，离线可用。
- `out/` 已在 `.gitignore` 里，不会进仓库。
