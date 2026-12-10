# Full-repository verification: full-repo-verify

- Old engine: `491b051d2e2bda2cc087537a7b9dd5273a9eca8a` (pre-fix); new engine: `bba4ddc03978c06ee568e8d535f93bda017565e8`
- Same entry point on both sides: the domain registry's `parse_text`.
- The new side also runs with `VERIFY_HAND_OFFS` on.
- Total parse CPU time: old 310.07 s, new 65.83 s (x4.71)
- Documents with any difference: 0

| Type | Documents | Parse OK | Failing | Identical old vs. new | Different | Verify OK | Verify failed | CPU old (s) | CPU new (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dec` | 51 | 51 | 0 | 51 | 0 | 51 | 0 | 13.10 | 3.12 |
| `feat` | 109 | 109 | 0 | 109 | 0 | 109 | 0 | 287.23 | 60.55 |
| `gol` | 2 | 2 | 0 | 2 | 0 | 2 | 0 | 0.03 | 0.01 |
| `qa` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 5.04 | 1.16 |
| `req` | 14 | 14 | 0 | 14 | 0 | 14 | 0 | 0.47 | 0.13 |
| `sop` | 3 | 3 | 0 | 3 | 0 | 3 | 0 | 2.90 | 0.55 |
| `sysrs` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.67 | 0.15 |
| `tsk` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 0.55 | 0.13 |
| `txt` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.08 | 0.03 |
| **all** | 189 | 189 | 0 | 189 | 0 | 189 | 0 | 310.07 | 65.83 |
