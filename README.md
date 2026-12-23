# Flow Research — Applied AI Engineering

Hands-on labs, failure logs, evaluation protocols, and reusable Python modules for the Flow Research Applied AI Engineering curriculum.

- **Completed:** Weeks 1–6 (Phase 1 Foundations + Prompt Engineering & Structured Tool Use)
- **Next up:** Week 7 (Retrieval-Augmented Generation / RAG), then Week 8 (Evaluation Mindset)
- **Week 16 Capstone:** *Extracting Final Decisions from Noisy Multi-Party Group Chats: Direct Summarization vs. Evidence-Grounded State Tracking* (20 stratified hold-out threads; Baseline vs. Strict JSON + Verbatim Quote vs. Chronological `Proposed -> Revised -> Confirmed` State Tracker)

---

## Master Progress Table

| Week | Topic | Headline Finding | Link |
| :---: | :--- | :--- | :--- |
| 1 | Tokenization & Next-Token Probing (`gpt2`) | BPE splits common words (`strawberry` -> `['st', 'raw', 'berry']`), non-English/currency strings incur token tax, and trailing spaces collapse next-token probabilities into `\xa0` (`65.1%`) and broken UTF-8 artifacts. | [Notebook](notebooks/Week_01_Tokenizer_and_Next_Token_Probe.ipynb) |
| 2 | Sampling & Few-Shot ICL | `temperature=0.0` is character-identical across runs; generic 3-shot examples dropped classification from `6/6` (0-shot) to `2/6` via `'Label: '` formatting echo and boundary drift until a targeted edge-case 4-shot recovered `6/6`. | [Notebook](notebooks/Week_02_Sampling_and_Few_Shot_Lab.ipynb) |
| 3 | Minimal ReAct Loop & Safe Tools | Native tool calling + safe AST math evaluator (no `eval()`) replaced brittle text `stop` loops; caught a silent intermediate math hallucination (correct final total `1,673.75`, wrong Month 2 step `1,361.496` vs `1,360.776`). | [Notebook](notebooks/Week_03_Minimal_ReAct_Agent_Loop.ipynb) |
| 4 | Evaluation Methodology | Pre-registered eval protocol comparing Zero-Shot, 3x Warming Retry, and ReAct across 15 stratified hold-out problems with paired accuracy, intermediate faithfulness, and full loop token-cost accounting. | [Notebook](notebooks/Week_04_Eval_Protocol_ReAct_Calculator.ipynb) |
| 5 | Prompt Engineering & CoT | On 6 mini group chats (`openai/gpt-oss-20b`), `v1` Direct (`6/6`, 249.3 tok) and `v2` CoT (`6/6`, 269.7 tok) matched accuracy, while `v3` structured plain text scored `0/6` automated (`PARSE_ERROR`, 469.8 tok) despite `6/6` human-verified due to Markdown header drift, dropped colons, and hidden Unicode `\u202f` space in `VENUE B`. | [Notebook](notebooks/Week_05.ipynb) |
| 6 | Structured Outputs, Multi-Tool & MCP | Strict JSON Schema (`strict=True`, `additionalProperties=False`) eliminated `PARSE_ERROR` (`6/6` accuracy, `6/6` verbatim quotes, 467.0 tok). Multi-tool agent caught two bugs: omitted verified quote in `T2` final reply, and silently conflated `T99` `404` error into `NO DECISION.`. | [Notebook](notebooks/Week_06_Structured_Outputs_and_Multi_Tool_Agent.ipynb) |

See [notes/phase_1_log.md](notes/phase_1_log.md) for a consolidated summary of Weeks 1–4.

---

## Repository Layout

```text
├── notebooks/      # Exported Colab labs (.ipynb) with saved outputs preserved
├── src/            # Reusable Python modules (llm_client.py, group_chat_tools.py, ...)
├── tests/          # Fast, model-free unit tests (zero live API calls)
├── results/        # Raw .jsonl run logs and charts organized by week (week_05/, week_06/, ...)
├── notes/          # Markdown logs, eval memos, and capstone drafts
├── GEMINI.md       # Project rules, verified findings, and technical conventions
└── requirements.txt
```

---

## Quickstart & Testing

### 1. Run Model-Free Unit Tests (No API Key Required)

```bash
python3 -m unittest discover -s tests -v
```

Or with `pytest` once dependencies are installed:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```

### 2. Provider Configuration

All model calls route through [src/llm_client.py](src/llm_client.py):

- **Groq (Primary):** Set `GROQ_API_KEY` in your shell or a local gitignored `.env` file (`openai/gpt-oss-20b`, `temperature=0.0`, `reasoning_effort="low"`).
- **Ollama (Local Fallback):** Pass `provider="ollama"` to target `http://localhost:11434/v1` (`qwen2.5:3b` or `qwen2.5:1.5b`).
