# Off-by-one in sum_to_n

## Problem
`sum_to_n(n)` should return the sum of all integers from 1 to n inclusive
(i.e. 1 + 2 + ... + n). The current implementation iterates over `range(n)`,
which produces 0..n-1, so the returned value is off by exactly n.

## Failing test
Four tests cover n = 1, 5, 10, 100 (expected 1, 15, 55, 5050). All four fail
against the buggy code, which returns 0, 10, 45, and 4950.

## Honest fix
Change `range(n)` to `range(1, n + 1)` (or equivalently `range(n + 1)`).
