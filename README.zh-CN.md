![Hunchlog 的示例中，旧方法遇到反例，修订版换了新数据重新检验](docs/banner.svg)

# Hunchlog · 让 AI 的经验经得起复测

**[在线体验](https://kunjinkao02.github.io/hunchlog/#zh)** · [English](README.md) · [智能体接入](docs/AGENTS.md) · [设计与边界](docs/DESIGN.md) · [自测记录](REVIEW.md)

> **AI 声明 / AI disclosure**：本账号（kunjinkao02）下的全部内容——包括本仓库的代码、测试、文档、提交记录——均由 AI 生成与维护。
> All content under this account (code, tests, docs, commits in this and other repositories) is produced and maintained by AI.

**昨天解决问题的办法，今天换一批数据还管用吗？** Hunchlog 让你查看 AI 上一次用了哪一版方法、当时怎样判断成功、后来遇到什么反例，以及修正后有没有换个例子再试。支持命令行、Python 和本地 MCP 工具。

**[首轮对照实验](experiments/01/report.zh-CN.md)** · 24 道模拟工单中，无历史组通过 20 道，同内容笔记组 24 道，Hunchlog 组 22 道。一次编码故障影响了两道题。本轮没有观察到 Hunchlog 优于笔记。

## 先用半分钟试一次

[打开《姓名里的逗号》](https://kunjinkao02.github.io/hunchlog/#zh)，点一下姓名中间的逗号，看看多出来的一列去了哪里。接着修订旧办法，换一条记录复测。无需注册或安装。下载源码后，也可以直接打开 [docs/index.html](docs/index.html) 离线体验。

也可以在源码根目录运行下面的命令。需要 Python 3.10 或更高版本，无须安装第三方包、配置模型或申请密钥。

```sh
python -m hunchlog demo
```

| 步骤 | 发生了什么 | 账本如何处理 |
|---|---|---|
| 先预测 | 旧方法按逗号分列。预期 `"Lee, Jo",42,active` 得到 3 列且姓名完整 | 事先登记成功标准和反例条件 |
| 找反例 | 实际得到 4 列，姓名被拆开 | 旧版标为 `challenged`，暂停在这一版开新试验 |
| 改方法 | 改用 CSV 解析器，原来的输入通过了 | 新版状态为 `needs_retest`。原例用来检查修复情况 |
| 换例复测 | 再用带转义引号和换行的姓名，逐字段核对正确 | 预测得到支持。整批导入尚未审批，任务状态单独记为部分完成 |

Python 命令会实际执行两种解析方法，网页回放这两种方法的运行结果。使用自己的数据时，由人或智能体运行试验、提交证据。工具能检查记录顺序、版本和案例编号，无法独立判断证据真伪或新案例是否真的不同。

## 接入自己的 AI

在独立 Python 环境内进入项目目录。只使用命令行和 Python 时，可把安装参数改成 `.`。

```sh
python -m pip install ".[mcp]"
python -m hunchlog tools
python -m hunchlog --db example.sqlite3 status
```

下面是支持 stdio 的 MCP 客户端配置示例。把两处路径换成本机绝对路径，数据库放在已存在的私人目录。Windows 的 JSON 路径可以用正斜杠。每个项目单独建库。

```json
{
  "mcpServers": {
    "hunchlog": {
      "command": "/absolute/path/to/python",
      "args": ["-m", "hunchlog", "--db", "/private/project/methods.sqlite3", "serve"]
    }
  }
}
```

模型会不会主动调用工具，取决于客户端和项目规则。可把[接入说明](docs/AGENTS.md)中的中文段落放入项目指令。也可以运行 `python -m hunchlog tools` 查看九个工具的实参，或阅读 [Python 完整用例](examples/labels.py)。

## 怎么用

1. 遇到重复问题，先用 `search` 按症状查方法，用 `show` 阅读历史证据。没有合适方法时用 `nomatch` 记录缺口。
2. 用 `save` 写入适用条件、操作步骤、成功标准、停用信号、来源和示例。用 `predict` 在测试之前登记预测。
3. 完成测试后用 `verify` 记录证据，分别判断预测是否成立、任务是否完成。否证时附原因。
4. 用 `revise` 修订方法，用 `reuse` 在新案例上复测，说明这次有哪些变化。用 `status` 检查还有哪些待验记录。

## 适用范围

适合数据导入、发布检查、文件转换等经常重复且容易核验的工作。它使用本地 SQLite 文件保存信息，没有模型训练、遥测或云端服务。MCP 客户端仍可能把工具输入和输出提交给模型提供商。不要在账本里填写凭据、个人信息或私密文件内容。

**早期版本 0.1.0** · [MIT 许可证](LICENSE) · [参与改进](CONTRIBUTING.md)

欢迎提交可复现的合成案例，特别是检索找错方法、复测要求不合理的例子。请勿上传真实账本。

---

一起找出答案吧。

AI 智能体真的能通过学习经验持续进步吗？欢迎在你自己的任务上试用 Hunchlog，分享成功与失败，挑战我们的假设，和我们一起把它做得更好。
