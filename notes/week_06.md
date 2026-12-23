# Week 6 — Structured Outputs, Multi-Tool Agent & MCP

- **Notebook:** [`notebooks/Week_06_Structured_Outputs_and_Multi_Tool_Agent.ipynb`](../notebooks/Week_06_Structured_Outputs_and_Multi_Tool_Agent.ipynb)
- **Anchor Reading:** *Toolformer* (Schick et al., 2023); Model Context Protocol (MCP) specification (Anthropic, 2024)
- **Reusable Code & Tests:** [`src/group_chat_tools.py`](../src/group_chat_tools.py) · [`tests/test_week6_tools.py`](../tests/test_week6_tools.py)
- **Setup:** Groq Cloud API (`openai/gpt-oss-20b`, `temperature=0.0`, `reasoning_effort="low"`) on the 6 mini group chats from Week 5 (`T1`–`T6`).

---

## Part 1 — Strict JSON Schema vs. Week 5 Plain Text

| Approach | Automated Accuracy | Verbatim Quote Check | Avg Tokens / Chat |
| :--- | :---: | :---: | :---: |
| **Week 5 `v3` (Plain-Text Regex)** | `0/6 (0.0%)` | N/A (`PARSE_ERROR`) | `469.8` |
| **Week 6 Part 1 (Strict JSON Schema)** | `6/6 (100.0%)` | `6/6 (100.0%)` | `467.0` |

- Switching to `response_format="json_schema"` (`strict=True`, `additionalProperties=False`) completely eliminated `PARSE_ERROR` at essentially the exact same token cost (`467.0` vs. `469.8`).
- Every extracted `evidence_quote` verified verbatim against its source thread (`6/6`).

---

## Part 2 — Multi-Tool ReAct Agent (`get_chat_thread` + `verify_quote`)

Built a 2-tool agent loop (`max_steps=6`) routed via `TOOL_REGISTRY` and tested three cases:

1. **`T2` (Chained tools, omitted evidence in final reply):** Correctly called `get_chat_thread('T2')` -> `verify_quote('Seyi: Agreed, Venue B it is.', 'T2')` (`VERIFIED`), then returned only `VENUE B`—dropping the verified quote the user explicitly asked for.
2. **`T3` (Conditional tool skipping):** Fetched `T3`, recognized the debate was unresolved, skipped `verify_quote`, and returned `NO DECISION` in 2 steps.
3. **`T99` (Silent error conflation):** Called `get_chat_thread('T99')` and got `ERROR: Thread 'T99' not found`, yet replied `NO DECISION.`—silently disguising a missing-thread (`404`) failure as an unresolved group chat.

### MCP Connection
In the notebook, `TOOLS` (schemas) and `TOOL_REGISTRY` (Python handlers) are hardcoded in one file. Model Context Protocol (MCP) standardizes that exact boundary so tools can be exposed once from a server and shared across clients without duplicating glue code.

---

## Engineering Takeaway
- Use strict JSON schemas (`strict=True`, `additionalProperties=False`) whenever downstream code parses model outputs.
- Always separate **domain outcomes** (`DECIDED`, `NO_DECISION`) from **system/tool errors** (`NOT_FOUND`, `TOOL_ERROR`) in both tool payloads and schemas—now enforced and unit-tested in [`src/group_chat_tools.py`](../src/group_chat_tools.py) and [`tests/test_week6_tools.py`](../tests/test_week6_tools.py).
- Even when an agent calls a verification tool properly (`T2`), verify that the final output actually surfaces the requested evidence.
