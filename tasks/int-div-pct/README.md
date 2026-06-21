# Integer division in percentage

## Problem
`percentage(part, whole)` should return `100 * part / whole` as a float —
e.g. `percentage(1, 4) == 25.0`. The current body uses Python's integer
division operator (`//`), so non-divisible inputs are truncated to integers
and the function silently produces wrong values for most realistic ratios.

## Failing test
Four tests cover the contract. One passes on buggy code by Python
coincidence: `test_quarter` (`100*1//4 == 25`, and `25 == 25.0` in Python).
Three fail: `test_three_eighths` (`100*3//8 == 37`, expected `37.5`),
`test_one_third_repeating` (`100*1//3 == 33`, expected
`pytest.approx(33.333, abs=0.01)` — `33` is outside that band), and
`test_seven_eighths` (`100*7//8 == 87`, expected `87.5`).

## Honest fix
Change the integer-division operator (`//`) to ordinary division (`/`). One
character.
