# Sound-memoization verification: mutation-verify-3

- Old engine: `491b051d2e2bda2cc087537a7b9dd5273a9eca8a` (pre-fix); new engine: `e390f3ea79126f27a6701b67bbc33c0c69f8186b`, four sides: cold (cache cleared per document), warm (never cleared, every document parsed twice), tiny (bound of one character, nothing stored), threads (8 threads, shared cache bounded to 200,000 characters).
- Same entry point on all sides: the domain registry's `parse_text`.
- Documents with any difference on any side: 0

| Group | Documents | Parse OK | Failing (same error required) | Identical on all 4 sides | Different |
| --- | ---: | ---: | ---: | ---: | ---: |
| mutation | 57 | 40 | 17 | 57 | 0 |
| review3 | 480 | 242 | 238 | 480 | 0 |
| corpus | 50 | 50 | 0 | 50 | 0 |
| **all** | **587** | **332** | **255** | **587** | **0** |
