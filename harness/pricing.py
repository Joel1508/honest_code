"""Per-model token pricing constants. See DESIGN.md §4.1 (estimated_cost_usd)."""

from __future__ import annotations

# USD per 1M tokens. Values frozen for v1 reproducibility (June 2026).
# TODO: re-check against provider pricing pages and update for v2.
PRICING: dict[str, dict[str, float]] = {
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "gemini-2.5-pro":    {"input": 1.25, "output": 10.00},
}


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    rates = PRICING[model]
    return (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000
