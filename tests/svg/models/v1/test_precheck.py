# Copyright (C) 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Tests for the raw-text pre-check of ``svg`` (REQ-009, the pre-check part of ACC-005)."""

from __future__ import annotations

import unittest

from biz.dfch.specmgr.svg.models.v1._errors import SvgPrecheckError
from biz.dfch.specmgr.svg.models.v1._precheck import MAX_BLOCK_BYTES, MAX_BODY_BYTES, check_body_size, precheck

from ._fixtures import PLAIN_BODY, SVG_OPEN

_EXTERNAL_ENTITY = (
    '<?xml version="1.0"?>\n'
    '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>\n'
    f"{SVG_OPEN}<title>&xxe;</title></svg>"
)

_BILLION_LAUGHS = (
    '<?xml version="1.0"?>\n'
    "<!DOCTYPE lolz [\n"
    ' <!ENTITY lol "lol">\n'
    ' <!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">\n'
    ' <!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">\n'
    "]>\n"
    f"{SVG_OPEN}<title>&lol3;</title></svg>"
)


class TestPrecheck(unittest.TestCase):
    """Tests for ``precheck``."""

    def test_returns_the_utf8_bytes_of_an_accepted_text(self) -> None:
        text = PLAIN_BODY.replace("Order flow", "Bestellfluß ✓")

        self.assertEqual(precheck(text), text.encode("utf-8"))

    def test_a_leading_byte_order_mark_is_kept(self) -> None:
        text = "﻿" + PLAIN_BODY

        result = precheck(text)

        self.assertTrue(result.startswith(b"\xef\xbb\xbf<svg"))

    def test_sizes_are_the_documented_limits(self) -> None:
        self.assertEqual(MAX_BODY_BYTES, 4_194_304)
        self.assertEqual(MAX_BLOCK_BYTES, 65_536)

    def test_a_doctype_with_an_external_entity_is_rejected_with_the_fix(self) -> None:
        with self.assertRaises(SvgPrecheckError) as ctx:
            precheck(_EXTERNAL_ENTITY)

        message = str(ctx.exception)
        self.assertIn("`<!DOCTYPE`", message)
        self.assertIn("(file line 2)", message)
        self.assertIn("fix: remove the `<!DOCTYPE ...>` declaration", message)

    def test_a_billion_laughs_entity_set_is_rejected(self) -> None:
        with self.assertRaises(SvgPrecheckError) as ctx:
            precheck(_BILLION_LAUGHS)

        self.assertIn("`<!DOCTYPE`", str(ctx.exception))

    def test_an_entity_declaration_without_a_doctype_is_rejected(self) -> None:
        text = f'{SVG_OPEN}\n<title>a</title>\n<!-- <!ENTITY a "b"> -->\n</svg>'

        with self.assertRaises(SvgPrecheckError) as ctx:
            precheck(text)

        self.assertIn("`<!ENTITY`", str(ctx.exception))
        self.assertIn("(file line 3)", str(ctx.exception))

    def test_the_scan_covers_the_whole_text(self) -> None:
        text = PLAIN_BODY + "<!DOCTYPE svg>"

        with self.assertRaises(SvgPrecheckError):
            precheck(text)

    def test_a_non_utf8_encoding_declaration_is_rejected_with_the_fix(self) -> None:
        for declaration in (
            '<?xml version="1.0" encoding="ISO-8859-1"?>',
            "<?xml version='1.0' encoding='windows-1252' standalone='no'?>",
            '<?xml version="1.0" encoding = "UTF-16"?>',
            '﻿<?xml version="1.0" encoding="latin1"?>',
        ):
            with self.subTest(declaration=declaration):
                with self.assertRaises(SvgPrecheckError) as ctx:
                    precheck(declaration + "\n" + PLAIN_BODY)

                self.assertIn("only UTF-8 is accepted", str(ctx.exception))
                self.assertIn('fix: save the file as UTF-8 and write `encoding="UTF-8"`', str(ctx.exception))

    def test_a_utf8_or_absent_encoding_declaration_is_accepted(self) -> None:
        for declaration in (
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<?xml version="1.0" encoding="utf-8" standalone="no"?>',
            '<?xml version="1.0"?>',
            '﻿<?xml version="1.0" encoding="UTF-8"?>',
        ):
            with self.subTest(declaration=declaration):
                precheck(declaration + "\n" + PLAIN_BODY)

    def test_an_encoding_word_outside_the_declaration_is_ignored(self) -> None:
        text = f'{SVG_OPEN}<title>a</title><text encoding="ISO-8859-1">x</text></svg>'

        precheck(text)

    def test_a_text_larger_than_both_limits_together_is_rejected(self) -> None:
        limit = MAX_BODY_BYTES + MAX_BLOCK_BYTES
        frame = f"{SVG_OPEN}<title>a</title><!----></svg>"
        at_limit = frame.replace("<!---->", "<!--" + "x" * (limit - len(frame)) + "-->")
        self.assertEqual(len(at_limit.encode("utf-8")), limit)

        precheck(at_limit)
        with self.assertRaises(SvgPrecheckError) as ctx:
            precheck(at_limit + "\n")

        self.assertIn(f"the text is {limit + 1} bytes", str(ctx.exception))

    def test_the_size_is_measured_in_encoded_bytes(self) -> None:
        limit = MAX_BODY_BYTES + MAX_BLOCK_BYTES
        text = "é" * (limit // 2 + 1)
        self.assertLess(len(text), limit)

        with self.assertRaises(SvgPrecheckError):
            precheck(text)

    def test_a_lone_surrogate_is_rejected_as_a_precheck_error(self) -> None:
        with self.assertRaises(SvgPrecheckError) as ctx:
            precheck(PLAIN_BODY.replace("Order", "Or\ud800der"))

        self.assertIn("cannot be encoded as UTF-8", str(ctx.exception))


class TestCheckBodySize(unittest.TestCase):
    """Tests for ``check_body_size``."""

    def test_the_limit_itself_is_accepted_and_one_byte_more_is_rejected(self) -> None:
        check_body_size(0)
        check_body_size(MAX_BODY_BYTES)

        with self.assertRaises(SvgPrecheckError) as ctx:
            check_body_size(MAX_BODY_BYTES + 1)

        self.assertIn(f"{MAX_BODY_BYTES + 1} bytes", str(ctx.exception))
        self.assertIn("fix: reduce the image", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
