# GNUTax Formula DSL

The compute layer's `source.formula` strings are evaluated as Python expressions
inside a sandbox that restricts node types and exposes a curated set of
primitives. The same formula text is human-readable AND machine-executable.

## References

| Token | Meaning |
|---|---|
| `line(N)` | Value of line `N` on the **current form**. Engine recursively computes if not yet done. |
| `line(form, N)` | Value of line `N` on a different form (e.g. `line("Schedule_3", 19900)`). |
| `slip_sum(SLIP, box)` | Sum of `box` values across all slips of type `SLIP` (e.g. `slip_sum("T4", 14)`). Box can be string or int — coerced. |
| `rates.PATH` | Concrete rate value (e.g. `rates.federal.tax_brackets`, `rates.cpp.max_pensionable`). Resolved at engine startup from `lib/rates/{year}.json`. |
| `indexed("alias")` | Convenience for `rates.federal.indexed_amounts.<alias>` resolved through the fuzzy alias map. Returns the primary value. |

## Functions

| Function | Purpose |
|---|---|
| `apply_brackets(income, brackets)` | Apply progressive tax brackets. `brackets` is a list of `{lower, upper, rate}`. Returns total tax. |
| `non_neg(x)` | Equivalent to `max(0, x)`. Floor at zero. |
| `phase_out(amount, income, threshold, rate)` | Reduce `amount` by `rate * max(0, income - threshold)`, floored at zero. Common for age amount, spouse amount, OAS. |
| `min(...)`, `max(...)`, `abs(...)` | Standard. Multi-arg supported. |
| `if_else(cond, then_val, else_val)` | Ternary. Use this rather than Python's `x if c else y` for clarity. |

## Supported Python operators

`+`, `-`, `*`, `/`, `//`, `%`, `**`, unary `-`, comparison ops, `and`/`or`/`not`, attribute access on rate trees, function calls of allowed functions. Numeric literals only — no string operations, no list/dict literals (except as function arguments).

## Legacy syntax accepted

The engine pre-processes formula strings:
- `line_NNNNN` → `line(NNNNN)`
- `@rates.X.Y` → `rates.X.Y`
- `(=VALUE)` annotations from generator (e.g. `rates.federal.basic_personal_amount(=16129)`) → stripped before parsing
- Trailing English clarifications in parentheses like `"(employment portion)"` are treated as scaffolds (formula not yet executable; engine returns 0 with a warning).

## Examples

```
# Net income = Net before adjustments minus social benefits repayment, floored at zero
non_neg(line(23400) - line(23500))

# Federal tax on taxable income — apply 2025 brackets
apply_brackets(line(26000), rates.federal.tax_brackets)

# Canada employment amount — capped
min(line(10100) + line(10400), indexed("canada_employment_amount"))

# Age amount — phases out 15% above $45,522
phase_out(indexed("age_amount"), line(23600), indexed("age_amount_threshold"), 0.15)

# Refund
non_neg(line(48200) - line(43500))
```

## Outside the DSL

If a formula can't be expressed in the DSL (e.g. requires complex multi-form
state, or is just narrative TODO text), set `source.kind = "scaffold"` or write
a Python helper in `engine/computed_lines.py` and reference it as
`compute_via("function_name", arg1, arg2)`.
