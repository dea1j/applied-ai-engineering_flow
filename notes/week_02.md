# Week 2 — Context, Sampling & Few-Shot In-Context Learning

- **Notebook:** [`notebooks/Week_02_Sampling_and_Few_Shot_Lab.ipynb`](../notebooks/Week_02_Sampling_and_Few_Shot_Lab.ipynb)
- **Setup:** Groq Cloud API (`openai/gpt-oss-20b`), `top_p=1.0`
  - **Experiment A (Temperature Sweep):** `temperature` in `[0.0, 0.7, 1.3]` (3 runs each)
  - **Experiment B (Few-Shot Sensitivity):** `temperature=0.0`, `max_tokens=10` on a 6-case borderline support-ticket classification set (`BILLING`, `BUG`, `FEATURE`)

---

## Key Findings

### 1. Experiment A — Temperature & Sampling Variance
- **`temperature=0.0` (Greedy):** All 3 runs produced identical output character-for-character (*"The migration failed because the new column was defined as NOT NULL without a default..."*).
- **`temperature=0.7`:** Each run sampled a distinct, valid failure mode (dropping a referenced table, foreign-key violation on duplicate parent references, `VARCHAR`-to-`INT` truncation).
- **`temperature=1.3`:** Generated further diverse failure modes (unique index on duplicates, concurrent write deadlock) and varied sentence openings.

### 2. Experiment B — Few-Shot Count, Format & Order

| Prompt Variant | Score | Failure Mode Observed |
| :--- | :---: | :--- |
| **0-Shot** | `6/6 (100.0%)` | None |
| **3-Shot (Clean `Ticket:/Label:`)** | `2/6 (33.3%)` | 3 format echoes (`'Label: BILLING'`, `'Label: BUG'`, `'Label: FEATURE'`) + 1 boundary flip on Ticket #4 (`BUG` -> `BILLING`) |
| **3-Shot (Reordered & `->` format)** | `5/6 (83.3%)` | Format echo fixed; Ticket #4 still flipped to `BILLING` |
| **4-Shot (Targeted Edge Case)** | `6/6 (100.0%)` | Adding one payment-plus-UI-bug boundary example fixed Ticket #4 cleanly |

### 3. Why 0-Shot Beat Generic 3-Shot
- `openai/gpt-oss-20b` is instruction-tuned and already strong zero-shot on straightforward classification.
- Repeating `Label:` in generic 3-shot examples caused the model to echo the prefix, and generic examples shifted the decision boundary on Ticket #4 (*"My card was declined even though I have funds, and the error modal is blank."*). Few-shot examples only helped once they encoded a specific, non-obvious edge-case rule.

---

## Engineering Takeaway
- Use `temperature=0.0` for deterministic classification, extraction, and tool calling; reserve higher temperatures for brainstorming or retry loops.
- Always benchmark few-shot prompts against a 0-shot baseline, watch for prompt-induced format echoing, and reserve few-shot slots for genuinely ambiguous edge cases.
