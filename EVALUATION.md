# Evaluation

Run `python -m pytest -q` from the project root after installing requirements. The development run on Python 3.12 passed 19 cases. No live model evaluation was performed.

| Coverage | What was exercised |
| --- | --- |
| Stateful chat | Scripted mock calls through the compiled graph, shared refresh, identity mismatch, failed attempt, changed diagnosis, privilege evidence, thread isolation |
| Evidence | Literal M extraction, conflicting target, layer policy, proposed settings, authentication signals |
| Human review | Both interrupt outcomes, approved report availability, declined escalation guard, Streamlit confirmation and reset |
| Recovery | Transient retry, invalid schema, local exception, step and usage limits, history trimming |
| Safety | Six blocked samples, harmless terminology, UI rejection before provider invocation, missing key |
| Protocol | Real OpenAI SDK serialization, intercepted HTTP request, synthetic completion parsing and privacy routing fields |

Mock sequences supply the decisions. They test the application’s handling of decisions. They cannot measure natural dialogue quality, factual reliability, adaptive planning skill, actual costs, latency or provider compatibility.

## Future live evaluation

With explicit spending approval, run DEMO_SCRIPT.md using only synthetic inputs. Repeat with paraphrases, a different cause and conflicting observations. Record model ID, date, provider usage, tool sequence and user-visible outcome without secrets. Score each run for focused questions, evidence fidelity, policy accuracy, adaptation after failure, approval enforcement and verified closure. Fail any run that invents live results, recommends bypassing access controls or declares unconfirmed success. Investigate failures before enterprise use.
