# Working in DataBridge

- Keep the runtime model in charge of conversation, tool selection and interpretation. Python enforces evidence checks, budgets, input safety and human decisions.
- Keep policy.toml synthetic. Never commit local configuration, real incident text, reports or keys. Review staged changes and ignored paths.
- Keep tools local and read-only. Never execute M, SQL or model-supplied code. Never bypass permissions or send a report.
- Run `python -m pytest -q` with mocked models after changes. Exercise approval, rejection and recovery for any graph change. Obtain explicit authorization before any paid call, deployment or merge.
- Keep the walkthrough and demo synchronized with the graph. Separate mock results from live evaluations.
