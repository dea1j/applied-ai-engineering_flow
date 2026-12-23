# Week 1 — Transformer Mechanics: Tokenization & Next-Token Probing

- **Notebook:** [`notebooks/Week_01_Tokenizer_and_Next_Token_Probe.ipynb`](../notebooks/Week_01_Tokenizer_and_Next_Token_Probe.ipynb)
- **Model Probed:** `openai-community/gpt2` (124M parameters, BPE tokenizer, 50,257-token vocabulary)
- **Core Concepts:** Byte-Pair Encoding (BPE) tokenization, embeddings, self-attention intuition, autoregressive next-token distributions.

---

## Key Findings

### 1. Subword Splits & Token Tax
- `'raw'` encodes as a single token (`['raw']`, id `1831`), while `'strawberry'` splits into three subwords (`['st', 'raw', 'berry']`, ids `[301, 1831, 8396]`).
- Because BPE merges byte sequences based on corpus frequency rather than spelling rules, non-English text, rare words, and currency symbols split into more tokens per word ("token tax"), and the model does not directly see individual characters inside merged subwords.

### 2. The Trailing-Space Trap
- For `'The capital of Nigeria is'`, every top-10 next-token prediction started with a leading space (`' the'` 8.67%, `' now'` 6.24%, `' a'` 6.03%).
- Adding a single trailing space (`'The capital of Nigeria is '`) collapsed the distribution into formatting artifacts and broken UTF-8 sequences: `'\xa0'` (65.10%), `''` (8.32%), `'Â'` (4.13%), and `'_____'` (1.29%).
- **Why:** BPE attaches spaces to the *start* of words. Ending a prompt with a standalone space pushes the model out of its normal distribution into messy scraped-HTML / fill-in-the-blank patterns.

### 3. Contextual Prediction vs. Factual Recall
- On an open-ended prompt (`'Yesterday I walked into the'`), GPT-2 placed sensible probability mass on physical locations (`' store'` 7.58%, `' office'` 7.10%, `' room'` 2.69%, `' house'` 2.33%).
- On a factual prompt (`'The capital of Nigeria is'`), probability spread thinly over generic continuations, showing how limited factual recall is in a small 124M base model.

### 4. Arithmetic as Surface Pattern Matching
- On `'2 + 2 ='`, 8 of the top 10 predictions were numbers, but GPT-2 ranked `' 3'` (10.19%), `' 1'` (9.16%), `' 2'` (8.42%), and `' 0'` (7.52%) ahead of `' 4'` (5.50%).
- The model learned the syntactic rule (*a number follows `=`*) without executing actual arithmetic.

---

## Engineering Takeaway
Next-token generation is statistical prediction over subword chunks. Always strip trailing whitespace from prompt templates, and offload deterministic operations like math or character counting to external tools instead of relying on token probabilities.
