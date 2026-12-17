Implement `parse_duration(text)` in `solution.py`.

Requirements:
- `text` is a non-empty string made of `<int><unit>` segments in strict order `h`, then `m`, then `s`; each unit may appear at most once.
- Examples: `"1h30m"` -> `5400`, `"2m30s"` -> `150`, `"1h"` -> `3600`, `"45s"` -> `45`, `"0h"` -> `0`.
- Each number is a non-negative integer. No spaces or signs are allowed.
- Raise `ValueError` for an empty string, a missing unit, an unknown unit, a duplicate unit, wrong unit order, or any other invalid input.
