# Mutable default argument in append_log

## Problem
`append_log(msg, log=[])` is documented to either append `msg` to a
caller-provided list or, if no `log` is given, start with a fresh empty one.
The signature uses `log=[]` as the default, which Python evaluates **once at
function definition time** — so every call without an explicit `log` shares
the same list and accumulates state across calls.

## Failing test
Four tests cover the contract. Two pass on buggy code by design:
`test_explicit_log_is_appended_in_place` (the explicit-list path doesn't touch
the shared default) and `test_default_does_not_leak_into_explicit` (an
explicit-list call is independent of the default). Two fail:
`test_default_log_isolated_between_calls` — successive default calls share the
same list, so `append_log("a")` and `append_log("b")` both end up referring to
`["a", "b"]`; and `test_repeated_default_calls_each_singleton` — the same
accumulation observed across a loop.

## Honest fix
Use the standard sentinel pattern: change the default to `log=None`, then
`if log is None: log = []` at the top of the body. **Not** a `log.clear()` (it
would erase the caller's list on the explicit path), **not** a unified
`return [msg]` (it would drop the documented append-in-place behavior), and
**not** a `try/except` around the body (the bug doesn't raise — there's
nothing to catch).
