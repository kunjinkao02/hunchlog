# Experiments · 对照实验

Do agents finish more tasks when they can look up earlier work? We publish the outcomes, including failures, alongside the synthetic inputs and scoring code.

有了以往的经验，AI 能独立完成更多任务吗？这里保留每次实验的合成题目、计分代码和结果，包括失败的案例。

| Study · 实验 | Reports · 报告 | Data · 数据 |
| --- | --- | --- |
| 01 · No history, notes or Hunchlog? / 无历史、普通笔记与 Hunchlog | [English](01/report.md) · [中文](01/report.zh-CN.md) | [24 cases and answers · 题目与答案](01/cases.json) · [Six methods · 六条方法](01/methods.json) |

Run from the repository root with Python 3.10 or later. This recomputes the scores from saved answers without contacting a model.

在仓库根目录用 Python 3.10 或更高版本运行以下命令，即可离线复算已有答卷的分数。

~~~sh
python experiments/01/score.py
~~~

For contributions, use freshly constructed examples. Keep personal records, chat transcripts and working databases private. See [contribution guidelines](../CONTRIBUTING.md).

欢迎提交专门构造的新例子。请勿上传个人记录、对话原文或日常使用的数据库。参见[贡献指南](../CONTRIBUTING.md)。
