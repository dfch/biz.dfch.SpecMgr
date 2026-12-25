# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""`### Other Artifacts` in `req`, `gol`, `dec` and `sop` (feat-326-related-artifacts Phase 140, ACC-005).

REQ-005/REQ-006/REQ-007, for each of the four types:

- a document with `### Other Artifacts` holding mixed tags (UUID tags, full and bare `FEAT` ids, a tag
  that has its own typed sub-section, the same reference as in a typed sub-section) parses, at the end of
  `## Related Artifacts` (`sop`: before `### Sops`, which stays last);
- a malformed item, an unknown tag, a lowercase tag, a wrong id shape and a duplicate `(tag, id)` are
  rejected with an error that names the item's 1-based position and its first 40 characters, then the
  accepted tags (never the regex); an empty list is rejected by the engine (there is no item to name);
- the worst case of REQ-006 (a 200-character title, a three-digit position, the full tag list) fits the
  300-character `ValidateResult` cap on every capped channel: `validate` (body and full),
  `create_<d>`, `parse_<d>`, `update` and `edit` -- also for `rsk`, `prb`, `uc` and `vcr`, which gain
  `## Related Artifacts` in Phase 150 (REQ-008, inserted at its REQ-008 position);
- every document of the type in `docs/` parses unchanged (no `### Other Artifacts` in any of them); the
  packaged example and template show `### Other Artifacts` since Phase 160 (REQ-011), so the tests here
  start from the packaged example without it (`_related_artifacts_fixtures.packaged_without_section`).
"""

from __future__ import annotations

import importlib
import re
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

from biz.dfch.specmgr.dec.models.v1 import parse_dec
from biz.dfch.specmgr.feat.tools._paths import FEAT_DIR_ENV_VAR
from biz.dfch.specmgr.general.models import ValidateResult
from biz.dfch.specmgr.general.tools._doc_paths import DOCS_DIR_ENV_VAR
from biz.dfch.specmgr.general.tools._packaged_data import read_packaged_text
from biz.dfch.specmgr.general.tools.edit import edit
from biz.dfch.specmgr.general.tools.update import update
from biz.dfch.specmgr.general.tools.validate import _MAX_VALIDATE_ERROR_CHARS, validate
from biz.dfch.specmgr.gol.models.v1 import parse_gol
from biz.dfch.specmgr.models.md import OtherArtifactsBase, RelatedArtifactsBase
from biz.dfch.specmgr.models.md._reference_tags import (
    reference_tag_list,
)
from biz.dfch.specmgr.models.md.common_sections import (
    OTHER_ARTIFACTS_ITEM_PREFIX_CHARS,
    OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS,
    _other_artifacts_item_label,
)
from biz.dfch.specmgr.req.models.v1 import parse_req
from biz.dfch.specmgr.sop.models.v1 import parse_sop

from ._related_artifacts_fixtures import packaged_without_section

_REPO_ROOT = Path(__file__).resolve().parents[3]

#: The four types that gain `### Other Artifacts` in their existing `## Related Artifacts` (REQ-007).
_TYPES: tuple[str, ...] = ("req", "gol", "dec", "sop")

_PARSE: dict[str, Callable[[str], Any]] = {"req": parse_req, "gol": parse_gol, "dec": parse_dec, "sop": parse_sop}

#: The four types that gain `## Related Artifacts` in Phase 150 (REQ-008), with the H2 that follows it.
_NEW_HOLDERS: dict[str, str] = {
    "rsk": "More Information",
    "prb": "More Information",
    "uc": "Related Information",
    "vcr": "More Information",
}

_UUID_A = "11111111-1111-4111-8111-111111111111"
_UUID_B = "22222222-2222-4222-8222-222222222222"
_UUID_C = "33333333-3333-4333-8333-333333333333"

#: Mixed tags: UUID tags (one with notes), a full and a bare `FEAT` id, `REQ` (a tag with its own typed
#: sub-section) and the three tags feat-326 added.
_MIXED_ITEMS = (
    f"- UC {_UUID_A}: A use case\n"
    "\n"
    "  Notes on the use case.\n"
    "\n"
    "- FEAT feat-326-related-artifacts: The feature, full id\n"
    "- FEAT feat-326: The feature, bare id\n"
    f"- REQ {_UUID_B}: A requirement in the catch-all\n"
    f"- SOP {_UUID_C}: An SOP\n"
    f"- TSK {_UUID_A}: A task list\n"
    f"- SET {_UUID_B}: A set\n"
    f"- SVG {_UUID_C}: An image\n"
)

#: The expected `(tag, id)` pairs of :data:`_MIXED_ITEMS`, in order.
_MIXED_PAIRS = [
    ("UC", _UUID_A),
    ("FEAT", "feat-326-related-artifacts"),
    ("FEAT", "feat-326"),
    ("REQ", _UUID_B),
    ("SOP", _UUID_C),
    ("TSK", _UUID_A),
    ("SET", _UUID_B),
    ("SVG", _UUID_C),
]

_FORMAT_FIX = (
    f"not '<TAG> <id>: <title>'; TAG one of {reference_tag_list()}, FEAT id feat-NNN-slug or feat-NNN, other ids a UUID"
)

#: The REQ-006 worst case: a 200-character title.
_WORST_TITLE = "T" * 200

#: A position with three digits (99 valid items before the rejected one).
_WORST_POSITION = 100


def _example(doc_type: str) -> str:
    """The packaged example (frontmatter and body) without its feat-326 reference section."""
    result = packaged_without_section(doc_type, "example")
    return result


def _body(text: str) -> str:
    """The body of a full document text (frontmatter removed)."""
    result = text.split("\n---\n", 1)[1].lstrip("\n")
    return result


def _section(items: str) -> str:
    """An `### Other Artifacts` section holding ``items``, followed by its blank line."""
    result = f"### Other Artifacts\n\n{items}\n"
    return result


def _insert_position(doc_type: str, text: str) -> int:
    """The index in ``text`` where `### Other Artifacts` goes (REQ-005).

    The end of `## Related Artifacts` (the line of the next H2), and for `sop` the line of `### Sops`.
    """
    start = text.index("\n## Related Artifacts\n")
    anchor = "\n### Sops\n" if doc_type == "sop" else "\n## "
    result = text.index(anchor, start + 1) + 1
    return result


def _with_other_artifacts(doc_type: str, text: str, items: str) -> str:
    """``text`` with an `### Other Artifacts` holding ``items`` at its REQ-005 position."""
    position = _insert_position(doc_type, text)
    result = text[:position] + _section(items) + text[position:]
    return result


def _item_label(position: int, text: str) -> str:
    """The REQ-006 item label: the 1-based position and the first 40 characters, quoted; the quoted text cut to
    42 characters, since escaping can make it up to four times longer (Phase 190, G2)."""
    prefix = text[:OTHER_ARTIFACTS_ITEM_PREFIX_CHARS]
    quoted = repr(prefix)
    cut = len(text) > OTHER_ARTIFACTS_ITEM_PREFIX_CHARS or len(quoted) > OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS
    ellipsis = "..." if cut else ""
    result = f"item {position} {quoted[:OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS]}{ellipsis}"
    return result


def _format_error(position: int, text: str) -> str:
    """The full validator text for an item that does not match."""
    result = f"{_item_label(position, text)}: {_FORMAT_FIX}"
    return result


#: The malformed item texts of the worst cases: a 200-character title, and (Phase 190, G2) a prefix whose quoted
#: form escapes every character -- backslashes (two characters each) and control characters (four each).
_WORST_BAD_TEXTS = {
    "long title": f"REQ {_UUID_A} {_WORST_TITLE}",
    "backslashes": "REQ " + "\\" * 120 + _WORST_TITLE,
    "control characters": "REQ " + "\x01\x1b\x7f" * 40 + _WORST_TITLE,
}


def _worst_items(bad_text: str = _WORST_BAD_TEXTS["long title"]) -> tuple[str, str]:
    """``(items, expected validator text)`` of the REQ-006 worst case: the malformed ``bad_text`` item at 100."""
    valid = "".join(
        f"- TXT 00000000-0000-4000-8000-{index:012d}: Item {index}\n" for index in range(_WORST_POSITION - 1)
    )
    result = (valid + f"- {bad_text}\n", _format_error(_WORST_POSITION, bad_text))
    return result


def _assert_fits(test: unittest.TestCase, message: str, expected: str) -> None:
    """The validator text appears whole within the capped message (REQ-006)."""
    test.assertIn(expected, message)
    test.assertLessEqual(message.index(expected) + len(expected), _MAX_VALIDATE_ERROR_CHARS, message)


def _reset_caches() -> None:
    for doc_type in (*_TYPES, *_NEW_HOLDERS):
        module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools._cache")
        getattr(module, f"reset_{doc_type}_cache")()


def _tool(doc_type: str, name: str) -> Callable[..., Any]:
    """The ``<name>_<type>`` tool function."""
    module = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.tools.{name}_{doc_type}")
    result = getattr(module, f"{name}_{doc_type}")
    return result


class TestSharedBases(unittest.TestCase):
    """REQ-005: the field order of the shared bases and of each domain's re-declared classes."""

    def test_the_base_field_order(self) -> None:
        self.assertEqual(
            list(RelatedArtifactsBase.model_fields),
            ["requirements", "decisions", "goals", "risks", "other_artifacts"],
        )
        self.assertEqual(list(OtherArtifactsBase.model_fields), ["items"])

    def test_every_domain_re_declares_every_field_with_its_own_classes(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                body = importlib.import_module(f"biz.dfch.specmgr.{doc_type}.models.v1.body")
                related = body.RelatedArtifacts
                self.assertTrue(issubclass(related, RelatedArtifactsBase))
                self.assertTrue(issubclass(body.OtherArtifacts, OtherArtifactsBase))
                expected = ["requirements", "decisions", "goals", "risks", "other_artifacts"]
                if doc_type == "sop":
                    expected.append("sops")
                self.assertEqual(list(related.model_fields), expected)
                owners = {
                    "requirements": body.Requirements,
                    "decisions": body.Decisions,
                    "goals": body.Goals,
                    "risks": body.Risks,
                    "other_artifacts": body.OtherArtifacts,
                }
                for name, cls in owners.items():
                    self.assertEqual(related.model_fields[name].annotation, cls | None, name)


class TestOtherArtifactsParses(unittest.TestCase):
    """A document with mixed tags in `### Other Artifacts` parses (ACC-005)."""

    def test_mixed_tags_parse_in_every_type(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_other_artifacts(doc_type, _example(doc_type), _MIXED_ITEMS)

                document = _PARSE[doc_type](text)

                related = document.body.related_artifacts
                items = related.other_artifacts.items
                pairs = [tuple(item.text.split(":", 1)[0].split(" ", 1)) for item in items]
                self.assertEqual(pairs, _MIXED_PAIRS)
                self.assertEqual([str(note).strip() for note in items[0].notes], ["Notes on the use case."])
                self.assertIsNotNone(related.risks)
                if doc_type == "sop":
                    self.assertIsNotNone(related.sops)
                self.assertTrue(validate(type=doc_type, content=text, full=True).valid)

    def test_the_same_reference_in_a_typed_sub_section_is_allowed(self) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                example = _example(doc_type)
                typed = re.search(r"(?m)^- (REQ [0-9a-f-]{36}: .+)$", example).group(1)
                text = _with_other_artifacts(doc_type, example, f"- {typed}\n")

                self.assertTrue(validate(type=doc_type, content=text, full=True).valid)

    def test_sop_other_artifacts_after_sops_is_rejected(self) -> None:
        example = _example("sop")
        start = example.index("\n### Sops\n")
        end = example.index("\n## ", start)
        text = example[: end + 1] + f"### Other Artifacts\n\n- UC {_UUID_A}: X\n\n" + example[end + 1 :]

        self.assertFalse(validate(type="sop", content=text, full=True).valid)


class TestOtherArtifactsRejects(unittest.TestCase):
    """Rejected items name their position and first 40 characters, then the accepted tags (ACC-005)."""

    _CASES: tuple[tuple[str, str, int, str | None], ...] = (
        # (case, items, position of the rejected item, its text)
        ("malformed", f"- UC {_UUID_A}: ok\n- UC {_UUID_B} no colon\n", 2, f"UC {_UUID_B} no colon"),
        ("unknown-tag", f"- XYZ {_UUID_A}: unknown tag\n", 1, f"XYZ {_UUID_A}: unknown tag"),
        ("lowercase-tag", f"- uc {_UUID_A}: lowercase tag\n", 1, f"uc {_UUID_A}: lowercase tag"),
        ("feat-with-uuid", f"- FEAT {_UUID_A}: wrong id shape\n", 1, f"FEAT {_UUID_A}: wrong id shape"),
        ("uuid-tag-with-feat-id", "- REQ feat-326: wrong id shape\n", 1, "REQ feat-326: wrong id shape"),
        ("uppercase-uuid", f"- UC {_UUID_A.upper().replace('1', 'A')}: upper\n", 1, None),
    )

    def test_a_rejected_item_names_its_position_prefix_and_the_tags(self) -> None:
        for doc_type in _TYPES:
            for case, items, position, item_text in self._CASES:
                with self.subTest(doc_type=doc_type, case=case):
                    if item_text is None:
                        item_text = items[2:].rstrip("\n")
                    text = _with_other_artifacts(doc_type, _example(doc_type), items)

                    result = validate(type=doc_type, content=text, full=True)

                    self.assertFalse(result.valid)
                    expected = _format_error(position, item_text)
                    _assert_fits(self, result.errors[0].message, expected)
                    self.assertNotIn("(?P<", result.errors[0].message)

    def test_a_duplicate_pair_is_rejected(self) -> None:
        for doc_type in _TYPES:
            for items, position, item_text, pair, first in (
                (
                    f"- UC {_UUID_A}: one\n- REQ {_UUID_A}: two\n- UC {_UUID_A}: three\n",
                    3,
                    f"UC {_UUID_A}: three",
                    f"UC {_UUID_A}",
                    1,
                ),
                (
                    "- FEAT feat-326: one\n- FEAT feat-326-related-artifacts: two\n- FEAT feat-326: three\n",
                    3,
                    "FEAT feat-326: three",
                    "FEAT feat-326",
                    1,
                ),
            ):
                with self.subTest(doc_type=doc_type, pair=pair):
                    text = _with_other_artifacts(doc_type, _example(doc_type), items)

                    result = validate(type=doc_type, content=text, full=True)

                    self.assertFalse(result.valid)
                    expected = f"{_item_label(position, item_text)}: duplicate {pair}, already item {first}"
                    _assert_fits(self, result.errors[0].message, expected)

    def test_a_bare_and_a_full_feat_id_are_two_pairs(self) -> None:
        items = "- FEAT feat-326: bare\n- FEAT feat-326-related-artifacts: full\n"
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                text = _with_other_artifacts(doc_type, _example(doc_type), items)

                self.assertTrue(validate(type=doc_type, content=text, full=True).valid)

    def test_an_empty_list_is_rejected(self) -> None:
        for doc_type in _TYPES:
            for items in ("", "Some paragraph, no list.\n"):
                with self.subTest(doc_type=doc_type, items=items):
                    text = _with_other_artifacts(doc_type, _example(doc_type), items)

                    result = validate(type=doc_type, content=text, full=True)

                    self.assertFalse(result.valid)
                    self.assertIn("OtherArtifacts > items", result.errors[0].message)

    def test_the_label_quotes_short_items_whole(self) -> None:
        self.assertEqual(_item_label(1, "UC x"), "item 1 'UC x'")
        self.assertTrue(_item_label(2, "A" * 41).endswith("'" + "A" * 40 + "'..."))

    def test_the_quoted_prefix_is_capped_however_it_escapes(self) -> None:
        """Phase 190 (G2): escaping never makes the quoted prefix longer than 42 characters plus the ellipsis."""
        for name, text in {
            "backslashes": "\\" * 60,
            "control characters": "\x01" * 60,
            "short escaped": "\\" * 30,
            "plain": "A" * 40,
        }.items():
            with self.subTest(name=name):
                label = _other_artifacts_item_label(100, text)
                self.assertEqual(label, _item_label(100, text))
                quoted = label.removeprefix("item 100 ").removesuffix("...")
                self.assertLessEqual(len(quoted), OTHER_ARTIFACTS_ITEM_QUOTED_MAX_CHARS)
                self.assertEqual(label.endswith("..."), len(repr(text[:40])) > 42 or len(text) > 40)
        self.assertEqual(_other_artifacts_item_label(1, "A" * 40), "item 1 '" + "A" * 40 + "'")


class TestWorstCaseFitsTheCap(unittest.TestCase):
    """REQ-006: the worst-case error fits the 300-character cap on every capped channel."""

    def setUp(self) -> None:
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (root / "docs").mkdir()
        (root / "feat").mkdir()
        env = {DOCS_DIR_ENV_VAR: str(root / "docs"), FEAT_DIR_ENV_VAR: str(root / "feat")}
        self.enterContext(mock.patch.dict("os.environ", env))
        self.root = root
        _reset_caches()
        self.addCleanup(_reset_caches)

    def test_every_capped_channel(self) -> None:
        for case, bad_text in _WORST_BAD_TEXTS.items():
            with self.subTest(case=case):
                self._every_capped_channel(*_worst_items(bad_text))

    def _every_capped_channel(self, items: str, expected: str) -> None:
        for doc_type in _TYPES:
            with self.subTest(doc_type=doc_type):
                example = _example(doc_type)
                bad_full = _with_other_artifacts(doc_type, example, items)
                bad_body = _body(bad_full)
                messages: dict[str, str] = {}

                messages["validate full"] = validate(type=doc_type, content=bad_full, full=True).errors[0].message
                messages["validate body"] = validate(type=doc_type, content=bad_body, full=False).errors[0].message

                created_bad = _tool(doc_type, "create")(bad_body)
                self.assertIsInstance(created_bad, ValidateResult)
                messages["create"] = created_bad.errors[0].message

                path = self.root / f"bad-{doc_type}.md"
                path.write_text(bad_full, encoding="utf-8")
                parsed = _tool(doc_type, "parse")(str(path))
                self.assertIsInstance(parsed, ValidateResult)
                messages["parse"] = parsed.errors[0].message

                created = _tool(doc_type, "create")(_body(example))
                self.assertNotIsInstance(created, ValidateResult, created)
                updated = update(id=created.id, type=doc_type, content=bad_body)
                self.assertIsInstance(updated, ValidateResult)
                messages["update"] = updated.errors[0].message

                stored = _body(example)
                start = stored.index("\n## Related Artifacts\n")
                old_str = stored[start : _insert_position(doc_type, stored)]
                edited = edit(id=created.id, type=doc_type, old_str=old_str, new_str=old_str + _section(items))
                self.assertIsInstance(edited, ValidateResult)
                messages["edit"] = edited.errors[0].message

                for channel, message in messages.items():
                    with self.subTest(doc_type=doc_type, channel=channel):
                        _assert_fits(self, message, expected)

    def test_every_capped_channel_of_the_new_holders(self) -> None:
        """The same worst cases in the `## Related Artifacts` of `rsk`, `prb`, `uc` and `vcr` (REQ-008)."""
        for case, bad_text in _WORST_BAD_TEXTS.items():
            with self.subTest(case=case):
                self._every_capped_channel_of_the_new_holders(*_worst_items(bad_text))

    def _every_capped_channel_of_the_new_holders(self, items: str, expected: str) -> None:
        for doc_type, following in _NEW_HOLDERS.items():
            with self.subTest(doc_type=doc_type):
                example = _example(doc_type)
                anchor = f"\n## {following}\n"
                section = "\n## Related Artifacts\n\n" + _section(items).rstrip("\n") + "\n" + anchor
                bad_full = example.replace(anchor, section, 1)
                self.assertNotEqual(bad_full, example)
                bad_body = _body(bad_full)
                messages: dict[str, str] = {}

                messages["validate full"] = validate(type=doc_type, content=bad_full, full=True).errors[0].message
                messages["validate body"] = validate(type=doc_type, content=bad_body, full=False).errors[0].message

                created_bad = _tool(doc_type, "create")(bad_body)
                self.assertIsInstance(created_bad, ValidateResult)
                messages["create"] = created_bad.errors[0].message

                path = self.root / f"bad-{doc_type}.md"
                path.write_text(bad_full, encoding="utf-8")
                parsed = _tool(doc_type, "parse")(str(path))
                self.assertIsInstance(parsed, ValidateResult)
                messages["parse"] = parsed.errors[0].message

                created = _tool(doc_type, "create")(_body(example))
                self.assertNotIsInstance(created, ValidateResult, created)
                updated = update(id=created.id, type=doc_type, content=bad_body)
                self.assertIsInstance(updated, ValidateResult)
                messages["update"] = updated.errors[0].message

                edited = edit(id=created.id, type=doc_type, old_str=anchor, new_str=section)
                self.assertIsInstance(edited, ValidateResult)
                messages["edit"] = edited.errors[0].message

                for channel, message in messages.items():
                    with self.subTest(doc_type=doc_type, channel=channel):
                        _assert_fits(self, message, expected)


class TestExistingDocumentsParseUnchanged(unittest.TestCase):
    """REQ-007: every document of the four types in `docs/` parses unchanged; the packaged ones show the section."""

    #: The repository documents written with `### Other Artifacts` after the feature (Phase 190, I4: the DEC of the
    #: feature names the FEAT); every other document parses without it, as before.
    _WITH_OTHER_ARTIFACTS = frozenset({"e8e4dfc1-6e29-4eb1-9e3d-ced867d875d2"})

    def test_repository_documents(self) -> None:
        for doc_type in _TYPES:
            paths = sorted((_REPO_ROOT / "docs" / doc_type).rglob("*.md"))
            self.assertTrue(paths, doc_type)
            for path in paths:
                with self.subTest(path=str(path.relative_to(_REPO_ROOT))):
                    document = _PARSE[doc_type](path.read_text(encoding="utf-8"))
                    related = document.body.related_artifacts
                    if document.frontmatter.id in self._WITH_OTHER_ARTIFACTS:
                        self.assertIsNotNone(related.other_artifacts)
                        continue
                    self.assertTrue(related is None or related.other_artifacts is None)

    def test_packaged_example_and_template(self) -> None:
        """Without `### Other Artifacts` the packaged documents parse as before (Phase 160 added the section)."""
        for doc_type in _TYPES:
            for kind in ("example", "template"):
                with self.subTest(doc_type=doc_type, kind=kind):
                    document = _PARSE[doc_type](packaged_without_section(doc_type, kind))
                    self.assertIsNone(document.body.related_artifacts.other_artifacts)
                    full = _PARSE[doc_type](read_packaged_text(doc_type, kind))
                    self.assertIsNotNone(full.body.related_artifacts.other_artifacts)
                    full_dump = full.body.model_dump(mode="json")
                    full_dump["related_artifacts"].pop("other_artifacts")
                    plain_dump = document.body.model_dump(mode="json")
                    plain_dump["related_artifacts"].pop("other_artifacts")
                    self.assertEqual(full_dump, plain_dump)


if __name__ == "__main__":
    unittest.main()
