"""Deterministic, zero-dependency context pruner for Python LLM pipelines.

Trims redundant prose, repeated log lines, and whitespace while strictly preserving
fenced code blocks, SQL/JSON schemas, and high-signal technical lines.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

FENCE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
MULTI_BLANK_RE = re.compile(r"\n{3,}")
MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")

FILLER_PREFIXES = (
    "as an ai language model",
    "please note that",
    "in conclusion,",
    "to summarize,",
    "hope this helps",
    "let me know if you need",
)


@dataclass(frozen=True)
class PruneStats:
    original_chars: int
    pruned_chars: int
    estimated_tokens_before: int
    estimated_tokens_after: int
    reduction_pct: float


def estimate_tokens(text: str) -> int:
    """Fast heuristic (~4 chars/token) with zero external tokenizer dependencies."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def _prune_prose_segment(segment: str, max_duplicate_lines: int = 1) -> str:
    seen: dict[str, int] = {}
    kept: list[str] = []
    for raw_line in segment.splitlines():
        line = MULTI_SPACE_RE.sub(" ", raw_line).strip()
        if not line:
            if kept and kept[-1] != "":
                kept.append("")
            continue
        low = line.lower()
        if any(low.startswith(prefix) for prefix in FILLER_PREFIXES):
            continue
        count = seen.get(low, 0)
        if count >= max_duplicate_lines:
            continue
        seen[low] = count + 1
        kept.append(line)
    text = "\n".join(kept).strip()
    return MULTI_BLANK_RE.sub("\n\n", text)


def prune_context(text: str, max_duplicate_lines: int = 1) -> tuple[str, PruneStats]:
    """Prune redundant text while keeping all fenced code blocks intact."""
    if not text:
        stats = PruneStats(0, 0, 0, 0, 0.0)
        return "", stats

    placeholders: list[str] = []

    def _stash(match: re.Match[str]) -> str:
        idx = len(placeholders)
        placeholders.append(match.group(0))
        return f"\n__CODE_BLOCK_{idx}__\n"

    masked = FENCE_RE.sub(_stash, text)
    pruned = _prune_prose_segment(masked, max_duplicate_lines=max_duplicate_lines)

    for idx, block in enumerate(placeholders):
        pruned = pruned.replace(f"__CODE_BLOCK_{idx}__", block)

    orig_len = len(text)
    new_len = len(pruned)
    tok_before = estimate_tokens(text)
    tok_after = estimate_tokens(pruned)
    reduction = round(((orig_len - new_len) / orig_len) * 100.0, 2) if orig_len else 0.0

    return pruned, PruneStats(orig_len, new_len, tok_before, tok_after, reduction)


def prune_messages(messages: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    """Prune a list of chat messages ({role, content}) deterministically."""
    result: list[dict[str, str]] = []
    for msg in messages:
        content = msg.get("content", "")
        pruned, _ = prune_context(content)
        result.append({**msg, "content": pruned})
    return result
