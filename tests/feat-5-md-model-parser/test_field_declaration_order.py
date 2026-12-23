# SPDX-FileCopyrightText: 2026 Ronald Rink, d-fens GmbH, http://d-fens.ch
# SPDX-License-Identifier: AGPL-3.0-only

"""Confirms that ``BaseModel.model_fields`` preserves declaration order.

The generic heading-mapped parser sketched in
``tests/feat-5-md-model-parser/req_parser.py`` walks a model's fields via
``Model.model_fields`` and relies on that dict preserving declaration order
(including fields inherited from a base class). These tests pin down that
behavior with an explicit, committed test instead of an ad-hoc check.
"""

import unittest

from pydantic import BaseModel


class SampleOrderedModel(BaseModel):
    """Plain model with fields declared in a deliberately non-alphabetical order."""

    zeta: str = ""
    alpha: str = ""
    middle: str = ""
    beta: str = ""
    omega: str = ""


class SampleOrderedModelBase(BaseModel):
    """Base model contributing the first fields of an inheritance chain."""

    zeta: str = ""
    alpha: str = ""


class SampleOrderedModelDerived(SampleOrderedModelBase):
    """Derived model appending further fields after the inherited ones."""

    middle: str = ""
    beta: str = ""
    omega: str = ""


class TestFieldDeclarationOrder(unittest.TestCase):
    def test_model_fields_preserves_declaration_order(self):
        expected_order = ["zeta", "alpha", "middle", "beta", "omega"]

        sut = SampleOrderedModel

        result = list(sut.model_fields.keys())

        self.assertEqual(result, expected_order)

    def test_model_fields_preserves_inherited_field_order(self):
        expected_order = ["zeta", "alpha", "middle", "beta", "omega"]

        sut = SampleOrderedModelDerived

        result = list(sut.model_fields.keys())

        self.assertEqual(result, expected_order)


if __name__ == "__main__":
    unittest.main()
