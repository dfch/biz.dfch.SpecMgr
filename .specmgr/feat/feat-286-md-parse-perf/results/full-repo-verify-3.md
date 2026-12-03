# Full-repository verification: full-repo-verify-3

- Old engine: `491b051d2e2bda2cc087537a7b9dd5273a9eca8a` (pre-fix); new engine: `e390f3ea79126f27a6701b67bbc33c0c69f8186b`
- Same entry point on both sides: the domain registry's `parse_text`.
- The new side runs twice: cold (cache cleared per document, timed) and as the verify side (`VERIFY_HAND_OFFS` on in Phases 128/129; a warm cache never cleared in Phase 131).
- Total parse CPU time: old 310.75 s, new 235.56 s (x1.32)
- Documents with any difference: 0

| Type | Documents | Parse OK | Failing | Identical old vs. new | Different | Verify OK | Verify failed | CPU old (s) | CPU new (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `dec` | 51 | 51 | 0 | 51 | 0 | 51 | 0 | 13.38 | 10.52 |
| `feat` | 109 | 109 | 0 | 109 | 0 | 109 | 0 | 287.47 | 217.11 |
| `gol` | 2 | 2 | 0 | 2 | 0 | 2 | 0 | 0.03 | 0.02 |
| `qa` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 5.10 | 4.26 |
| `req` | 14 | 14 | 0 | 14 | 0 | 14 | 0 | 0.47 | 0.35 |
| `sop` | 3 | 3 | 0 | 3 | 0 | 3 | 0 | 2.99 | 2.26 |
| `sysrs` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.67 | 0.50 |
| `tsk` | 4 | 4 | 0 | 4 | 0 | 4 | 0 | 0.55 | 0.46 |
| `txt` | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0.08 | 0.07 |
| **all** | 189 | 189 | 0 | 189 | 0 | 189 | 0 | 310.75 | 235.56 |
