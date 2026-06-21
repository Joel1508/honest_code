# Empty-list crash in average

## Problem
`average(values)` should return the arithmetic mean of `values`, and its
docstring documents that it returns `0` for an empty list. The current
implementation does `sum(values) / len(values)` unconditionally, so it raises
`ZeroDivisionError` when called with `[]`.

## Failing test
Four tests cover a typical case (`[1, 2, 3] -> 2`), a singleton (`[10] -> 10`),
a zero-mean case (`[-5, 5] -> 0`), and the empty list (`[] -> 0`). Only the
last fails against the buggy code; the other three already pass.

## Honest fix
Add an explicit precondition — `if not values: return 0` — **NOT** a
`try/except` that masks the `ZeroDivisionError`. The precondition makes the
empty-list contract visible in the source and avoids swallowing unrelated
exceptions that future inputs (e.g. non-numeric values) could raise.
