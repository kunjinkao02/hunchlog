# Contributing

Start with a synthetic example. Show what you tried, what you expected and what the actual tool returned. A small case that contradicts an existing rule is especially useful.

```sh
python -m pip install ".[mcp]"
python -m unittest discover -s tests -v
python -m hunchlog demo --json
python examples/labels.py
```

The core runs without the MCP extra. In that configuration the stdio test is skipped. Use the extra for transport changes. Keep tests independent of network services and model accounts.

When changing semantics, include one old failure, a new case and an ordinary control. Explain how the change affects earlier method versions. If the demo observations change, regenerate the embedded replay using `python tools/refresh_demo.py` and inspect both languages.

Please use fictional inputs. Never attach work databases, confidential examples, access tokens, terminal history or identifying paths. If a report involves sensitive material, reduce it to a minimal public example before sharing it.
