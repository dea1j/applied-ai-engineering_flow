# Week 5 — Systematic Prompt Engineering & Chain-of-Thought

- **Notebook:** [`notebooks/Week_05.ipynb`](../notebooks/Week_05.ipynb)
- **Anchor Reading:** *Towards Understanding Chain-of-Thought Prompting: An Empirical Study of What Matters* (Wang et al., 2023)
- **Setup:** Groq Cloud API (`openai/gpt-oss-20b`, `temperature=0.0`, `reasoning_effort="low"`) evaluated on 6 mini multi-party group chats (`T1`–`T6`, covering revisions, banter, interleaved topics, and 2 unresolved `NO DECISION` threads).

---

## Results Comparison (Accuracy vs. Token Cost)

| Prompt Version | Automated Score | Human-Verified Score | Avg Tokens / Chat |
| :--- | :---: | :---: | :---: |
| **v1: Direct (Zero-Shot)** | `6/6 (100.0%)` | `6/6 (100.0%)` | `249.3` |
| **v2: Classic CoT (Step-by-Step)** | `6/6 (100.0%)` | `6/6 (100.0%)` | `269.7` |
| **v3: Structured Plain Text (Original)** | `0/6 (0.0%)` | `6/6 (100.0%)` | `469.8` |
| **v3b: Structured Plain Text (Fixed Parser)** | `6/6 (100.0%)` | `6/6 (100.0%)` | `420.7` |

---

## Key Failure Modes Caught

1. **Plain-text formatting drift (`v3` -> `0/6 PARSE_ERROR`):** Even though every decision in `v3` was right when read by hand, automated regex parsing failed on all 6 chats because the model converted `4. FINAL:` into Markdown headers (`4. **FINAL**\n   Sunday 6PM` and `**4. FINAL**\nVENUE B`), dropped the colon, moved the answer onto a new line, and on `T3` skipped the template to output bare `NO DECISION`.
2. **Hidden Unicode whitespace trap (`\u202f`):** In `T2`, the model emitted `VENUE\u202fB` using a narrow no-break space (`\u202f`) instead of a normal ASCII space—causing exact string comparison to fail unless whitespace is normalized.
3. **Token overhead without accuracy gain:** `v3` used nearly 2x as many tokens (`469.8` vs. `249.3`) with zero accuracy gain on these short 5–6 line chats.
4. **Evaluation ceiling effect:** Because the simplest `v1` baseline already scored `6/6 (100%)`, 6 short threads were too clean to show where CoT or state tracking beats direct prompting—confirming the need for longer, noisier threads in the Week 16 capstone.

---

## Engineering Takeaway
- Never depend on brittle regex over plain text in production pipelines; use constrained JSON schemas when downstream code parses outputs.
- Always inspect raw failures before trusting an automated metric (`0%` here was a parser/format bug, not a reasoning failure).
- Always log both strict (format + answer) and lenient (human/answer-only) scores alongside token cost.
