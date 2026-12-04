# Full-repository verification: full-repo-verify-2

- Old engine: `491b051d2e2bda2cc087537a7b9dd5273a9eca8a` (pre-fix); new engine: `228d4fb14f52d4f3ba0c4163cc87af694105bd40`
- Same entry point on both sides: the domain registry's `parse_text`.
- The new side also runs with `VERIFY_HAND_OFFS` on.
- Total parse CPU time: old 313.37 s, new 67.18 s (x4.66)
- Documents with any difference: 0

| Type | Documents | Parse OK | Failing | Identical old vs. new | Different | Verify OK | Verify failed | CPU old (s) | CPU new (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dec` | 51 | 51 | 0 | 51 | 0 | 51 | 0 | 13.11 | 3.13 |
| `feat` | 109 | 109 | 0 | 109 | 0 | 109 | 0 | 290.17 | 61.93 |
| `gol` | 2 | 2 | 0 | 2 | 0 | 2 | 0 | 0.03 | 0.01 |
| `qa` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 5.27 | 1.09 |
| `req` | 14 | 14 | 0 | 14 | 0 | 14 | 0 | 0.47 | 0.13 |
| `sop` | 3 | 3 | 0 | 3 | 0 | 3 | 0 | 2.92 | 0.57 |
| `sysrs` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.76 | 0.15 |
| `tsk` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 0.55 | 0.14 |
| `txt` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.08 | 0.04 |
| **all** | 189 | 189 | 0 | 189 | 0 | 189 | 0 | 313.37 | 67.18 |
