---
classification: null
created: '2026-12-23T06:55:11.582+01:00'
id: a19d1390-b71d-41f3-99a9-3dce605f81b1
status: accepted
type: dec
updated: '2026-12-23T06:55:31.618+01:00'
version: 1.0.0
---

# License the project under AGPL-3.0-only with two-line SPDX headers in every Python file

## Context and Problem Statement

The project is meant to be licensed under the GNU Affero General Public License version 3 only, but every place that declares the license says "version 3 or later": `pyproject.toml` since the first commit, `REUSE.toml`, `LICENSES/AGPL-3.0-or-later.txt`, `NOTICE`, the README and the 16-line GNU notice at the top of 1,239 Python files. 150 Python files have no header at all, 21 headers name the copyright holder without "d-fens GmbH", and the root `LICENSE` (the FSF text) differs in formatting from the SPDX text in `LICENSES/`.

## Decision Drivers

- The declared license must be the license the owner grants: AGPL-3.0-only.
- One copyright holder in every file: "Ronald Rink, d-fens GmbH, http://d-fens.ch".
- A header must be short and machine-readable; the full license text is in `LICENSE`.
- Every file keeps license and copyright information for `reuse lint` and the SPDX listing (DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c), and no specmgr document gets a header.
- The license text must exist once in content: `LICENSE` and `LICENSES/` must not drift.

## Considered Options

Three options: keep AGPL-3.0-or-later; change to AGPL-3.0-only and keep the 16-line GNU notice with its "any later version" sentence removed; change to AGPL-3.0-only with two SPDX lines per Python file.

## Decision Outcome

Chosen: AGPL-3.0-only with two SPDX lines (option 3). Every tracked Python file starts, after an optional shebang line, with `# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch` and `# SPDX-License-Identifier: AGPL-3.0-only`. `pyproject.toml`, `REUSE.toml`, `NOTICE` and the documentation declare AGPL-3.0-only; `LICENSES/AGPL-3.0-only.txt` replaces `LICENSES/AGPL-3.0-or-later.txt` and is a byte copy of the root `LICENSE` (the FSF text). A test pins the headers, the `pyproject.toml` license and the identity of the two license files.

### Consequences

- Releases from now on are AGPL-3.0-only; releases already published stay AGPL-3.0-or-later.
- A new Python file without the two lines fails the test suite.
- Non-Python files, specmgr documents included, stay covered by `REUSE.toml` (unchanged mechanism, new identifier).
- `LICENSES/AGPL-3.0-only.txt` is not the reflowed SPDX text that `reuse download` writes; `reuse lint` does not compare license texts, and the words are the same.

### Confirmation

`reuse lint` passes with `AGPL-3.0-only`; the header test passes; `cmp LICENSE LICENSES/AGPL-3.0-only.txt` exits 0. Implemented by FEAT feat-322-license.

## Roles and Responsibilities

### Accountable

dfch

### Responsible

- dfch

## Tags

- licensing
- reuse
- spdx

## Source

GitHub issue #322

## Related Artifacts

### Decisions

- DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: Declare license and copyright with REUSE.toml, check with reuse lint, publish the SPDX listing per release

## Pros and Cons

### Option 1: Keep AGPL-3.0-or-later

Pro: no change. Con: declares a license the owner does not intend to grant; future AGPL versions would apply without the owner's choice.

### Option 2: AGPL-3.0-only with the GNU notice minus "any later version"

Pro: the familiar notice. Con: 16 lines per file, duplicated 1,389 times; two copyright variants to unify anyway; the license is still read from the SPDX line by tools.

### Option 3: AGPL-3.0-only with two SPDX lines (chosen)

Pro: short, machine-readable, the REUSE style; one form in every file. Con: the GNU "how to apply" notice is not in the files; the license text is in `LICENSE` only.

## More Information

This decision amends DEC c7fd27ef-9d7c-4416-a3b8-08718c507a3c: its mechanism (`REUSE.toml`, `reuse lint`, the SPDX listing per release) is unchanged; the license identifier it names becomes `AGPL-3.0-only`, and the Python sources carry the two SPDX lines instead of the GNU notice.

## Updates

<!-- Newest entry first -- prepend new entries directly below this comment. -->

### 2026-12-23T06:55:11.582+01:00 - Accepted

Accepted by dfch; implemented by FEAT feat-322-license (GitHub issue #322).
