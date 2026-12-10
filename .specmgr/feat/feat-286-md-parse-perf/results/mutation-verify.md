# Mutation verification: mutation-verify

- Old engine: `491b051d2e2bda2cc087537a7b9dd5273a9eca8a` (pre-fix); new engine: `228d4fb14f52d4f3ba0c4163cc87af694105bd40`; the new engine also with `VERIFY_HAND_OFFS` on.
- Same entry point on all sides: the domain registry's `parse_text`; caches cleared before each document.
- Documents with any difference: 0

| Group | Documents | Parse OK | Failing (same error required) | Identical old vs. new | Different | Verify identical | Verify different |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| mutation | 57 | 40 | 17 | 57 | 0 | 57 | 0 |
| corpus | 50 | 50 | 0 | 50 | 0 | 50 | 0 |

## Documents

| Name | Type | Old engine outcome |
| --- | --- | --- |
| `req-adjacent-tags` | `req` | parses |
| `req-adjacent-then-stray` | `req` | fails: AssertionError |
| `tsk-adjacent` | `tsk` | parses |
| `tsk-adjacent-loose` | `tsk` | parses |
| `tsk-ordered-adjacent` | `tsk` | fails: ValidationError |
| `set-items-adjacent` | `set` | parses |
| `set-items-adjacent-2` | `set` | parses |
| `set-desc-adjacent` | `set` | parses |
| `set-notes-nested-adjacent` | `set` | fails: AssertionError |
| `txt-findings-adjacent` | `txt` | parses |
| `txt-ordered-adjacent` | `txt` | parses |
| `feat-req-adjacent` | `feat` | parses |
| `feat-scope-adjacent` | `feat` | parses |
| `uc-pre-adjacent` | `uc` | parses |
| `set-notes-nested-h2` | `set` | fails: AssertionError |
| `set-notes-nested-h3` | `set` | fails: AssertionError |
| `set-notes-setext` | `set` | fails: AssertionError |
| `txt-findings-nested-h2` | `txt` | parses |
| `txt-findings-nested-h3` | `txt` | parses |
| `req-tags-nested-h2` | `req` | fails: AssertionError |
| `feat-req-nested-h3` | `feat` | fails: ValidationError |
| `feat-req-nested-setext` | `feat` | fails: AssertionError |
| `req-separators-desc` | `req` | parses |
| `set-separator-notes` | `set` | parses |
| `txt-separator-quote` | `txt` | fails: AssertionError |
| `feat-separator-req` | `feat` | parses |
| `txt-ordered-ten-notes` | `txt` | parses |
| `set-notes-ordered-ten` | `set` | fails: AssertionError |
| `txt-reference-definition` | `txt` | parses |
| `req-reference-definition` | `req` | parses |
| `set-notes-fence-ws` | `set` | fails: AssertionError |
| `set-notes-comment-ml` | `set` | fails: AssertionError |
| `set-notes-blockquote` | `set` | fails: AssertionError |
| `set-notes-tab` | `set` | fails: AssertionError |
| `set-notes-autolink` | `set` | parses |
| `set-notes-thematic` | `set` | fails: AssertionError |
| `txt-fence-ws` | `txt` | parses |
| `feat-req-notes-fence` | `feat` | parses |
| `feat-req-notes-comment` | `feat` | parses |
| `req-crlf` | `req` | parses |
| `req-trailing-ws` | `req` | parses |
| `gol-tags-adjacent` | `gol` | parses |
| `gol-tags-nested-h2` | `gol` | fails: AssertionError |
| `req-plain` | `req` | parses |
| `uc-plain` | `uc` | parses |
| `tsk-plain` | `tsk` | parses |
| `qa-plain` | `qa` | parses |
| `prb-plain` | `prb` | parses |
| `gol-plain` | `gol` | parses |
| `rsk-plain` | `rsk` | parses |
| `dec-plain` | `dec` | parses |
| `sop-plain` | `sop` | parses |
| `feat-plain` | `feat` | parses |
| `vcr-plain` | `vcr` | parses |
| `sysrs-plain` | `sysrs` | parses |
| `txt-plain` | `txt` | parses |
| `set-plain` | `set` | parses |
