# Python LLM Context Pruner

![CI](https://github.com/Eelprofesor14/python-llm-context-pruner/actions/workflows/ci.yml/badge.svg)

Deterministic, **zero-dependency** Python 3 middleware that trims redundant prose, duplicated log lines, and boilerplate from LLM prompts while **preserving fenced code blocks and schemas verbatim**.

## Architectural Tradeoffs
- **Zero external dependencies:** No `tiktoken`, no heavy NLP models, no cold-start penalty in serverless or Apify Actors.
- **Deterministic & auditable:** Regex + line-level deduplication guarantees repeatable output in CI/CD and RLHF evaluation harnesses.
- **Code-safe:** Fenced code blocks (` ``` `) are stashed before prose pruning and restored untouched.

## Quick Start

```python
from context_pruner import prune_context

pruned, stats = prune_context(raw_prompt)
print(f"Saved {stats.reduction_pct}% ({stats.estimated_tokens_before} -> {stats.estimated_tokens_after} est. tokens)")
```

## Run Tests

```bash
pytest -v
```
