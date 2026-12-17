Implement `slugify(text)` in `solution.py`.

Requirements:
- `text` must be a `str`; otherwise raise `TypeError`.
- Convert to lowercase.
- Keep only ASCII letters and digits; replace every run of other characters with a single hyphen `-`.
- Strip leading and trailing hyphens.
- Examples: `"Hello, World!"` -> `"hello-world"`, `"  Hello   World  "` -> `"hello-world"`, `"a--b"` -> `"a-b"`, `"Café"` -> `"caf"`.
