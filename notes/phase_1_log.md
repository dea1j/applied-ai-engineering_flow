# Phase 1 Engineering Log (Weeks 1–4)

Consolidated findings, metrics, failure modes, and engineering takeaways from Phase 1 (Foundations) of the Flow Research Applied AI Engineering curriculum.

---

## Week 1 — Transformer Mechanics: Tokenization & Next-Token Distributions

- **Notebook:** [`notebooks/Week_01_Tokenizer_and_Next_Token_Probe.ipynb`](../notebooks/Week_01_Tokenizer_and_Next_Token_Probe.ipynb)
- **Model:** `openai-community/gpt2` (124M parameters, BPE tokenizer, 50,257-token vocabulary)

### Verified Findings
1. **Byte-level subword splits & token tax:** `'raw'` encodes as 1 token (`1831`), while `'strawberry'` splits into 3 subwords (`['st', 'raw', 'berry']`, ids `[301, 1831, 8396]`). Non-English text and currency symbols incur higher token counts per word because BPE merges follow corpus frequency rather than character boundaries.
2. **Trailing-space trap:** For `'The capital of Nigeria is'`, all top-10 next-token predictions carried a leading space (`' the'` 8.67%, `' now'` 6.24%, `' a'` 6.03%). Adding one trailing space (`'The capital of Nigeria is '`) collapsed the distribution into formatting artifacts and broken UTF-8 sequences: `'\xa0'` (65.10%), `''` (8.32%), `'Â'` (4.13%), and `'_____'` (1.29%).
3. **Arithmetic as pattern matching:** For `'2 + 2 ='`, the model predicted `' 3'` (10.19%), `' 1'` (9.16%), `' 2'` (8.42%), and `' 0'` (7.52%) ahead of `' 4'` (5.50%) — matching numeric syntax without computing math.

### Takeaway
Strip trailing whitespace in prompt templates and never rely on raw token probabilities for deterministic math or character-level string operations.

---

## Week 2 — Context, Sampling & In-Context Learning

- **Notebook:** [`notebooks/Week_02_Sampling_and_Few_Shot_Lab.ipynb`](../notebooks/Week_02_Sampling_and_Few_Shot_Lab.ipynb)
- **Setup:** Groq Cloud (`openai/gpt-oss-20b`), `top_p=1.0`; Experiment A across `temperature=[0.0, 0.7, 1.3]`, Experiment B on 6 borderline support tickets (`temperature=0.0`, `max_tokens=10`).

### Verified Findings
1. **Sampling determinism:** `temperature=0.0` produced identical character-for-character outputs across all 3 runs. `temperature=0.7` and `1.3` sampled distinct valid failure modes and varied sentence openings.
2. **Few-shot sensitivity (count, format, order):**
   - **0-Shot:** `6/6 (100.0%)`
   - **3-Shot (`Ticket:/Label:`):** `2/6 (33.3%)` — 3 failures from prompt-induced formatting echo (`'Label: BILLING'`, `'Label: BUG'`, `'Label: FEATURE'`) plus 1 decision-boundary drift on Ticket #4 (payment + blank error modal flipped `BUG` -> `BILLING`).
   - **3-Shot (Reordered & `->` format):** `5/6 (83.3%)` — eliminated format echo, but Ticket #4 still flipped to `BILLING`.
   - **4-Shot (Targeted edge case):** `6/6 (100.0%)` — adding one example explicitly encoding the payment-plus-UI-bug boundary fixed Ticket #4 without regressions.

### Takeaway
Always benchmark few-shot prompts against a 0-shot baseline. On instruction-tuned models, generic examples can hurt via format echoing and boundary drift; reserve few-shot slots for specific ambiguous edge cases.

---

## Week 3 — Reasoning & Minimal ReAct Agent Loops

- **Notebook:** [`notebooks/Week_03_Minimal_ReAct_Agent_Loop.ipynb`](../notebooks/Week_03_Minimal_ReAct_Agent_Loop.ipynb)
- **Setup:** Groq Cloud (`openai/gpt-oss-20b`, `temperature=0.0`, `reasoning_effort="low"`, `max_steps=6`) with a sandboxed AST `calculate()` tool (never `eval()`).

### Verified Findings
1. **Text ReAct vs. native tool calling:**
   - Classic text-based ReAct with `stop=["Observation:"]` triggered `400 output_parse_failed` because the stop sequence truncated the model's reasoning block mid-generation.
   - Prompting plain-text `Action: calculate(...)` without registering `tools` triggered `400 tool_use_failed`.
   - Switching to native function calling (`tools=TOOLS`, `tool_choice="auto"`) resolved both cleanly.
2. **Silent intermediate math hallucination (Test 2):** The agent passed the full compound expression (`1240*1.18*0.93*1.23`) in one tool call and got the exact final answer (`1,673.75448`), yet hallucinated the Month 2 intermediate step in prose (`1,463.2 * 0.93 = 1,361.496` instead of `1,360.776`).
3. **Graceful tool error recovery (Test 3):** `calculate('500 / 0')` returned `ERROR: division by zero` as a tool observation, and the agent recovered cleanly instead of crashing or looping.

### Takeaway
Match the loop protocol to native tool calling, sandbox evaluators via AST, return tool exceptions as structured observations, and verify intermediate reasoning claims separately from final-answer accuracy.

---

## Week 4 — Evaluation Protocol & Methodology

- **Notebook:** [`notebooks/Week_04_Eval_Protocol_ReAct_Calculator.ipynb`](../notebooks/Week_04_Eval_Protocol_ReAct_Calculator.ipynb)
- **Anchor Reading:** *AI Agents That Matter* (Kapoor et al., 2025)

### Verified Design Decisions
1. **Paired controlled comparison:** Hold model (`openai/gpt-oss-20b`), `reasoning_effort="low"`, parser, and hold-out split constant across three systems:
   - **Baseline A:** Zero-Shot Direct (`temperature=0.0`, no tools)
   - **Baseline B:** Warming Retry 3x (`temperature=[0.0, 0.5, 1.0]`, majority vote)
   - **Treatment:** Week 3 ReAct Agent (`max_steps=6`, AST `calculate()`)
2. **Stratified hold-out split (15 fresh problems, frozen before running):** 5 standard multi-step, 5 precision-heavy/compound, and 5 edge/adversarial cases (division by zero, distractor numbers, unit conversion, zero-quantity, negative balance).
3. **Pre-registered criteria & full cost accounting:** Require `>= 90%` final-answer accuracy, `>= 85%` intermediate-step faithfulness, and `>= 20` pp gain over Baseline B at `<= 2.5x` Baseline A's total token cost (counting all loop turns, schemas, and observations).
4. **Root-cause failure taxonomy:** `MENTAL_MATH_BYPASS`, `INTERMEDIATE_DRIFT`, `TOOL_ARG_ERROR`, `FORMULA_MISREAD`, `LOOP_TIMEOUT`.

---

## Carry-Forward Rules Into Phase 2 (Weeks 5+)

- Log both strict (format + answer) and lenient (answer-only) metrics, plus token cost per item.
- Keep `dev` and `test` splits strictly separated; never tweak prompts after inspecting hold-out results without creating a new split.
- Enforce machine-checked schemas and separate domain outcomes (`DECIDED`, `NO_DECISION`) from system/tool errors (`NOT_FOUND`, `TOOL_ERROR`).
