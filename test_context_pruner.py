from context_pruner import prune_context, prune_messages


def test_preserves_fenced_code_blocks_verbatim():
    raw = """
    Please note that this is a boilerplate intro.
    Please note that this is a boilerplate intro.

    ```sql
    COPY events (id, payload) FROM STDIN WITH (FORMAT csv);
    ```

    Hope this helps!
    """
    pruned, stats = prune_context(raw)
    assert "COPY events (id, payload) FROM STDIN WITH (FORMAT csv);" in pruned
    assert "Please note that" not in pruned
    assert "Hope this helps" not in pruned
    assert stats.reduction_pct > 25.0


def test_deduplicates_repeated_log_lines():
    raw = "\n".join(["INFO worker heartbeat ok"] * 10 + ["ERROR db timeout on shard 3"])
    pruned, stats = prune_context(raw)
    assert pruned.count("INFO worker heartbeat ok") == 1
    assert "ERROR db timeout on shard 3" in pruned
    assert stats.estimated_tokens_after < stats.estimated_tokens_before


def test_prune_messages_keeps_roles():
    msgs = [
        {"role": "system", "content": "You are a strict SQL auditor."},
        {"role": "user", "content": "To summarize, check this:\n\n```python\nx = 1\n```"},
    ]
    out = prune_messages(msgs)
    assert len(out) == 2
    assert out[0]["role"] == "system"
    assert "x = 1" in out[1]["content"]
