# DataBridge

A Streamlit assistant for analysts troubleshooting Power BI and Snowflake integrations. It uses LangGraph and native tool calls through OpenRouter. It can inspect sanitized evidence, suggest a reversible test and prepare a support draft. It has no enterprise connectors and cannot grant permissions, apply changes or send tickets.

## Run privately

Use Python 3.12 in the repository root. The following commands are for a POSIX shell.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Without configuration the app shows setup instructions. Stop it with Ctrl+C before changing settings. No API key is needed for tests.

### Enable a model only after authorizing spending

1. Create a dedicated, spending-limited [OpenRouter key](https://openrouter.ai/settings/keys). Never put it in a prompt, shell command, commit or screenshot.
2. In the project directory, run `(umask 077 && cp -n .env.example .env)` then `chmod 600 .env`. Check that `git check-ignore .env` prints `.env`.
3. In a private editor, put the key after `OPENROUTER_API_KEY=`. Set `OPENROUTER_MODEL=openai/gpt-4.1-mini` as a low-cost tool-calling starting point. Check current prices, tool support and routing eligibility before use. Existing environment variables take precedence.
4. Restart with the Streamlit command above. Open the local URL. Confirm the synthetic data notice and describe a problem. Each message or report decision can trigger multiple billable requests.

OpenRouter receives the model context, including tool results. Routing requests providers that deny data collection and support required parameters. This cannot guarantee zero retention. Use only invented examples, including in policy.toml. Replace real M literals, hostnames, identifiers and business values before submission. Screening cannot reliably detect confidential prose. Run privately without tracing, debug logging or public exposure.

## Learn the implementation

Start with [the walkthrough](CODE_WALKTHROUGH.md), [architecture](ARCHITECTURE.md), [evaluation](EVALUATION.md) and [demo](DEMO_SCRIPT.md). Edit policy.toml for a different synthetic tenant and restart. A new chat discards the session's graph. Refreshing the browser or restarting the process can lose progress. Download approved drafts before the next message.
