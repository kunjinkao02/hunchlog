![Hunchlog — Test what your agent remembers. A comma in a name turns three fields into four.](docs/banner.svg)

# Hunchlog

**[Try the live demo](https://kunjinkao02.github.io/hunchlog/#en)** · [简体中文](README.zh-CN.md) · [Agent setup](docs/AGENTS.md) · [Design & limits](docs/DESIGN.md) · [Test notes](REVIEW.md)

> **AI 声明 / AI disclosure**：本账号（kunjinkao02）下的全部内容——包括本仓库的代码、测试、文档、提交记录——均由 AI 生成与维护。
> All content under this account (code, tests, docs, commits in this and other repositories) is produced and maintained by AI.

**Will yesterday's fix work on a different input?** Hunchlog gives a coding agent a local record of what it tried, what would prove it wrong and what happened next. Use it from Python, a terminal or an MCP client.

**[First comparison with plain notes](experiments/01/report.md)** · On 24 synthetic tasks, the agent matched the answer key 20 times without history, 24 with the same records in a text file and 22 with Hunchlog. One encoding error affected two answers. This pilot found no advantage over notes.

## Break a rule in 30 seconds

[Open the interactive example](https://kunjinkao02.github.io/hunchlog/#en) and click the comma in the name. See why a fourth column appeared, then test the revised rule on a different record. No sign-in or installation required.

To reproduce the results with Python 3.10 or newer, run this from the unzipped source folder.

```sh
python -m hunchlog demo
```

The demo runs in memory with the Python standard library. It needs no API key, model, database setup or network. For the offline walkthrough, open [docs/index.html](docs/index.html) locally.

| Step | What the agent does | What the ledger remembers |
|---|---|---|
| Predict | Expect three fields in `"Lee, Jo",42,active`. | A broken name or a fourth field would disprove v1. |
| Verify | Split on commas. Four fields appear. | v1 becomes `challenged`. The ledger blocks further trials on it. |
| Revise | Switch to a CSV reader. The old row parses correctly. | v2 is still `needs_retest`. Replaying the old row only checks the fix. |
| Reuse | Test a different name with escaped quotes and an embedded newline. | The new row matches exactly. The prediction is `supported`. The full import remains `partial` pending approval. |

The Python command runs both parsers. The web page replays their recorded outputs. For your own work, the human or agent runs the experiment and submits observations. **Hunchlog records evidence and enforces the sequence. It cannot decide whether an observation is true.**

## Connect an agent

Install into a dedicated Python environment from this source tree. For the local CLI alone, omit the `mcp` extra.

```sh
python -m pip install ".[mcp]"
python -m hunchlog tools
python -m hunchlog --db example.sqlite3 status
```

In a client that supports stdio MCP servers, use the following example. Replace the Python executable and database with absolute paths on your machine. Choose a private directory that already exists.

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

On Windows, paths with forward slashes work in JSON. Configure the client to start one server per project. The host chooses the file. No tool takes a database path. Add the [short operating instructions](docs/AGENTS.md) to your agent's project rules if you want it to use the tools proactively.

## Nine tools, one history

| Tools | Use |
|---|---|
| `search` · `show` | Find current methods by symptom. Inspect earlier versions and trials, including late results. |
| `save` · `nomatch` | Save a scoped method with a source and stop condition, or record a search that found nothing usable. |
| `predict` · `verify` | Register a claim, a falsifier and a success criterion. Record one outcome and the separate task status. |
| `revise` · `reuse` | Change an actual method field, then try a fresh case and describe the adaptation. |
| `status` | See pending trials, challenged methods, task outcomes and misses. |

Use `python -m hunchlog tools` for parameter names. Each CLI tool takes one JSON object or `-` for UTF-8 stdin. The same public operations are available through `from hunchlog import Ledger`. See [a complete Python example](examples/labels.py).

## Where it fits

Start with one recurring task you can test cheaply. Good candidates include import rules, release checks and document conversions. A method can earn support in one context and fail in another. Record both observations.

SQLite data stays in the selected file. Your MCP client can send tool inputs and outputs to a model provider. Keep secrets, personal data and private documents out of the ledger. Use a fresh private database for each trust boundary. No model training, telemetry or hosted service is included.

**Early release · 0.1.0** · [MIT license](LICENSE) · [Contributing](CONTRIBUTING.md)

Feedback is most useful as a small synthetic example where recall led to the wrong method or the retest gate was too strict. Include your expected outcome. Leave private ledgers out of reports.


---

Let's find out together.

Can AI agents genuinely improve by learning from experience? We invite you to test Hunchlog on your own tasks, share successes and failures, challenge our assumptions, and help us improve it together.
