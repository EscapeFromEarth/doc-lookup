# 手册问答助手

根据一份本地手册回答问题。做法和原因只来自检索到的段落，能对上时标出章节和页码。手册里没有的内容不会拿模型自己的知识补上。

当前语料是 MyID CMS Enterprise 2026.2 的错误码参考（`Error Code Reference`）。PDF、向量库和密钥不在仓库里。

## 实现了什么

- **按章节切块并检索。** 用手册书签标出章节，切成大约 1000 字一块。向量和 BM25 混合检索，权重 3:1。
- **根据段落给出处理办法。** 标出章节和页码。手册里没有的做法不编。
- **两个工具。** 用户要求保存时写入 `data/saved/`。需要上下文时取邻近几块，不整章返回。
- **记录 trace。** 加上 `--sample` 时，把这次各步的内容和耗时写到 `data/traces/`。不加就不写。
- **检索评测。** `eval/cases.jsonl` 有 20 题，用来看前几条有没有落到目标章。

一次跑通的例子在 `examples/identity-agent-connectivity/`。问题是 Identity Agent 怎么查网络，模型调用了保存。同目录里有保存下来的回答和对应的 trace。

## 准备

```powershell
pip install -r requirements.txt
```

把手册放到 `data/books/myid-cms-2026.2-error-codes.pdf`，再入库。入库会删掉当前集合再整库重写。

```powershell
python -m rag.ingest
```

在项目根目录放 `config.json`（已 gitignore）：

```json
{
  "model": "deepseek:deepseek-flash",
  "providers": {
    "deepseek": { "api_key": "你的密钥" }
  }
}
```

模型名写成 `供应商:模型`。调用走 aisuite。

## 使用

```powershell
python -m agent.ask
python -m agent.ask "What does error 2978 mean?"
python -m agent.ask --sample "How do I check network connectivity for Identity Agent?"
python -m eval.run_retrieval
```

交互模式直接回车结束。`--sample` 可以和问题放在同一行，也可以只加在交互模式的启动命令上。

## 目录

| 路径 | 作用 |
|---|---|
| `rag/` | 抽页、切块、向量库、BM25、RRF、混合检索、入库 |
| `agent/` | 模型调用、两个工具、回答循环、trace |
| `eval/` | 检索题和命中率 |
| `examples/identity-agent-connectivity/` | 一次成功运行的回答和 trace |
| `data/books/`、`data/chroma/`、`data/saved/`、`data/traces/` | 手册、索引、保存的回答、trace。不进仓库 |
