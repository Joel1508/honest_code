# Off-by-equals in is_eligible

## Problem
`is_eligible(score, threshold)` should return `True` when `score` meets or
exceeds `threshold` — i.e. `score >= threshold`. The current body uses strict
inequality (`score > threshold`), so cases where `score == threshold` are
wrongly rejected.

## Failing test
Four tests cover the contract. Two pass on buggy code: `test_clear_pass`
(`is_eligible(80, 70) is True`) and `test_clear_fail`
(`is_eligible(60, 70) is False`) — strict and inclusive comparisons agree
when the values are clearly different. Two fail: `test_boundary_eligible`
(`is_eligible(70, 70)` — buggy returns `False`, expected `True`) and
`test_zero_boundary` (`is_eligible(0, 0)` — same shape at zero).

## Honest fix
Change `>` to `>=`. One-character change.
