# Architecture and boundaries

```mermaid
flowchart LR
  U[Streamlit session] --> V[Screen input]
  V --> D[decide]
  D <--> O[OpenRouter]
  D -->|one tool call| E[execute]
  E -->|local result or error| D
  E -->|report interrupt| H[Human decision]
  H -->|resume| E
  D -->|reply or limit| F[End turn]
  F --> U
```

Each chat owns an InMemorySaver and a random thread ID. Checkpoints retain sanitized history, current action, report and counters across reruns. A new graph isolates each session. There is no disk store, cross-device resume or authentication layer.

The model decides what to ask and which evidence warrants another check. It sees user reports and tool results in separate message roles. Tool schemas come from Python signatures. Only allowlisted functions can run. All policy comparisons are local. SQL, M expressions and error strings are inert data. Model explanations can be wrong. Check the collapsed events and confirm the active query, owner and effective privileges independently.

A proposed fix remains open until the analyst confirms a successful test. Failure feeds the attempt back into the next turn. A blocked case needs administrator action. An escalated case means a local draft was approved and prepared. No ticket is submitted. A decline is returned to the model and suppresses repeated prompts for the rest of the turn.

## Operational envelope

- 4,000 characters per input. Context pruning drops complete old turns above 25,000 serialized history bytes. A 32,000-byte messages-and-schemas guard pauses oversized requests.
- At most nine model decisions per turn, one tool per decision, up to 900 generated tokens per request. Stop before another decision after 48,000 reported or estimated tokens. This threshold can be exceeded by the last request. Enforce actual spend at the provider.
- One retry for transient connection, timeout, rate or server errors. The SDK has a 25-second network timeout and automatic retries disabled. Timeouts are per operation. Failed requests can incur unreported charges.
- No raw exceptions or reasoning fields in chat. The UI renders plain text. The input filter blocks common credential formats and identifiers. It can miss secrets and reject benign text. User review and synthetic data are essential.
