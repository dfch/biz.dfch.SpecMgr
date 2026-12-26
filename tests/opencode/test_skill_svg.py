# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""feat-275-svg Tasks 180.130 and 180.136: host-surface pins for the ``specmgr-svg`` skill and ``/svg-adopt`` (ACC-020).

The self-triggering ``.opencode/skill/specmgr-svg/SKILL.md`` holds every ``svg`` task and, above all, the
adopt flow (REQ-022, Design Notes "OpenCode host surface"): an absolute path; ``adopt_svg(path, title)``
for a new file, the ``question`` tool when no title is known; ``adopt_svg(path, id=...)`` to import a file
again (a file not adopted at its shard position, a damaged stored file, a regenerated image), with the
plain statement that a fresh block resets ``status``, ``version`` and ``created`` (Phase 160); ``language``
plus the EN ``id`` for a variant; a ``ValidateResult`` relayed verbatim; no file changed without consent;
the source file left in place; never commit. The ``/svg-adopt <path>`` command
(``.opencode/command/svg-adopt.md``, no dedicated subagent) is a thin wrapper: it parses ``$1`` and points
at the skill, without restating the flow. Both ship in the packaged harness bundle.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SKILL_DIR = _REPO_ROOT / ".opencode" / "skill" / "specmgr-svg"
_SKILL_PATH = _SKILL_DIR / "SKILL.md"
_COMMAND_PATH = _REPO_ROOT / ".opencode" / "command" / "svg-adopt.md"
_BUNDLE_PATH = _REPO_ROOT / "src" / "biz" / "dfch" / "specmgr" / "general" / "data" / "general_harness_bundle.json"
_SKILL_NAME = "specmgr-svg"

_TRIGGER_KEYWORDS: tuple[str, ...] = ("svg", "adopt", "import", "diagram", "image", "specmgr")

#: The tools and the resource the skill covers (every ``svg`` task).
_SURFACE: tuple[str, ...] = (
    "create_svg",
    "adopt_svg",
    "get_svg",
    "list_svg",
    "parse_svg",
    'edit(type="svg"',
    'update(type="svg"',
    'set_status(type="svg"',
    'set_classification(type="svg"',
    'validate(type="svg"',
    'delete(type="svg"',
    "specmgr://svg/rules",
)

#: The adopt flow's load-bearing phrases (ACC-020: new file, import again, title question, relay).
_ADOPT_FLOW: tuple[str, ...] = (
    "Use an absolute path",
    "adopt_svg(path, title)",
    "ask the user with the `question` tool",
    "adopt_svg(path, id=<the document's id>)",
    "not adopted at its shard position",
    "damaged the stored file",
    "regenerated the image",
    "`path` may be the stored file itself",
    "title is carried over",
    "`language`",
    "id=<the EN source's id>",
    "Relay a `ValidateResult` verbatim",
    "Never change a file without the user's consent",
    "source file was left in place",
    "You never commit",
)

#: Phrases that belong to the skill only; the command must not restate them.
_FLOW_ONLY_PHRASES: tuple[str, ...] = (
    "adopt_svg(",
    "absolute path",
    "ValidateResult",
    "title is carried over",
    "language",
    "id=",
)


def _read_text(path: Path) -> str:
    """Read a committed host-artifact file verbatim (a missing file is a hard failure)."""
    assert path.is_file(), path
    result = path.read_text(encoding="utf-8")
    return result


def _split_frontmatter(text: str) -> tuple[str, str]:
    """Split the leading ``---`` YAML block from the body (simple line split, no yaml dependency)."""
    lines = text.splitlines()
    assert lines and lines[0] == "---", "host artifact must open with a --- frontmatter delimiter"
    closing = [index for index in range(1, len(lines)) if lines[index] == "---"]
    assert closing, "host artifact frontmatter has no closing --- delimiter"
    frontmatter = "\n".join(lines[1 : closing[0]])
    body = "\n".join(lines[closing[0] + 1 :])
    result = (frontmatter, body)
    return result


def _parse_frontmatter(frontmatter: str) -> dict[str, str]:
    """Parse the single-line ``key: value`` frontmatter entries (no yaml dependency)."""
    result: dict[str, str] = {}
    for line in frontmatter.splitlines():
        if not line.strip():
            continue
        key, separator, value = line.partition(":")
        assert separator, f"frontmatter line is not key: value: {line}"
        result[key.strip()] = value.strip()
    return result


def _flat(text: str) -> str:
    """Collapse the hard-wrapped markdown's line breaks to single spaces (phrases may span lines)."""
    result = " ".join(text.split())
    return result


class TestSkillLocationAndFrontmatter(unittest.TestCase):
    """The skill lives at the singular skill/ path; two frontmatter keys; a self-triggering description."""

    def test_skill_file_exists(self) -> None:
        self.assertTrue(_SKILL_PATH.is_file())

    def test_frontmatter_has_exactly_name_and_description(self) -> None:
        frontmatter, _ = _split_frontmatter(_read_text(_SKILL_PATH))

        result = _parse_frontmatter(frontmatter)

        self.assertEqual(set(result), {"name", "description"})
        self.assertEqual(result["name"], _SKILL_NAME)
        self.assertEqual(result["name"], _SKILL_DIR.name)

    def test_description_is_third_person_and_carries_the_trigger_keywords(self) -> None:
        frontmatter, _ = _split_frontmatter(_read_text(_SKILL_PATH))
        description = _parse_frontmatter(frontmatter)["description"]

        self.assertTrue(description.startswith("Use when"))
        for keyword in _TRIGGER_KEYWORDS:
            with self.subTest(keyword=keyword):
                self.assertIn(keyword, description.lower())


class TestSkillHoldsTheAdoptFlow(unittest.TestCase):
    """ACC-020: the adopt flow (new file, import again, the title question, the ValidateResult relay)."""

    def setUp(self) -> None:
        _, body = _split_frontmatter(_read_text(_SKILL_PATH))
        self.body = _flat(body)

    def test_every_step_of_the_adopt_flow_is_named(self) -> None:
        for phrase in _ADOPT_FLOW:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.body)

    def test_the_import_again_case_states_the_reset_of_a_fresh_block(self) -> None:
        # Phase 160: repairing an unreadable block writes a fresh block through adopt_svg
        for phrase in (
            "a fresh block is written with the same id",
            "resets `status` to `draft`, `version` to the type's schema version, `created` and `updated` to now",
            "drops the `classification`",
            "restore the status with `set_status`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.body)

    def test_two_blocks_and_a_foreign_id_are_not_imported_again(self) -> None:
        # feat-275-svg Task 190.150 (reviews G1 and G4)
        for phrase in (
            'Not for a stored file with more than one specmgr block, or with `id="specmgr"` on another element: '
            "`adopt_svg` rejects both",
            "remove the extra block, keeping the one with this document's frontmatter, or give the other element "
            "another `id`",
            "there is no `draft -> final`: restore `final` in two steps, `review` first, then `final`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.body)

    def test_the_version_hand_fix_branches_on_the_signatures(self) -> None:
        # feat-326 ACC-012 (REQ-014): the newer signature asks the user first; adopt_svg refuses such a block
        for phrase in (
            "branch on its signature. `written with a newer schema version`: stop and ask the user with the "
            "`question` tool whether a newer SpecMgr wrote the file",
            "a newer SpecMgr -- tell the user to upgrade SpecMgr and touch nothing",
            "a hand edit of the version -- set only the `version:` line to the value the error names",
            "unsure -- change nothing (`adopt_svg` refuses such a block)",
            "`not a version in the schema history`",
            "follow `specmgr://schema-history/svg`",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.body)
        self.assertNotIn("`version is mandatory`", self.body)
        self.assertLess(
            self.body.index("`written with a newer schema version`"), self.body.index("set or add only the `version:`")
        )

    def test_the_new_file_case_precedes_the_import_again_case(self) -> None:
        self.assertLess(self.body.index("adopt_svg(path, title)"), self.body.index("adopt_svg(path, id="))

    def test_every_svg_task_is_covered(self) -> None:
        for name in _SURFACE:
            with self.subTest(name=name):
                self.assertIn(name, self.body)


class TestSvgAdoptCommand(unittest.TestCase):
    """Task 180.136: ``/svg-adopt <path>`` parses ``$1``, points at the skill, does not restate the flow."""

    def setUp(self) -> None:
        frontmatter, body = _split_frontmatter(_read_text(_COMMAND_PATH))
        self.frontmatter = _parse_frontmatter(frontmatter)
        self.body = body

    def test_frontmatter_carries_a_description_only_and_no_agent(self) -> None:
        self.assertEqual(set(self.frontmatter), {"description"})
        self.assertIn("$1", self.frontmatter["description"])

    def test_the_command_takes_dollar_one_and_references_the_skill(self) -> None:
        self.assertIn("`$1`", self.body)
        self.assertIn("`specmgr-svg` skill", self.body)
        self.assertIn("adopt flow", self.body)
        self.assertIn("question", self.body)
        self.assertIn("Do not commit", self.body)

    def test_the_command_does_not_restate_the_flow(self) -> None:
        for phrase in _FLOW_ONLY_PHRASES:
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, self.body)
        self.assertLess(len(self.body.split()), 80)

    def test_there_is_no_dedicated_subagent(self) -> None:
        agents = _REPO_ROOT / ".opencode" / "agent"
        self.assertEqual(sorted(agents.glob("*svg*")), [])


class TestHarnessBundle(unittest.TestCase):
    """Both files ship verbatim in the packaged harness bundle (REQ-022)."""

    def test_the_skill_and_the_command_are_in_the_bundle(self) -> None:
        bundle = json.loads(_BUNDLE_PATH.read_text(encoding="utf-8"))
        files = {entry["path"]: entry["content"] for entry in bundle["files"]}

        self.assertEqual(files["skill/specmgr-svg/SKILL.md"], _read_text(_SKILL_PATH))
        self.assertEqual(files["command/svg-adopt.md"], _read_text(_COMMAND_PATH))


if __name__ == "__main__":
    unittest.main()
