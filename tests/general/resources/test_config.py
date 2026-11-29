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

"""Tests for the specmgr://config resource (feat-51-mcp-cwd, plus the static similarity (feat-134 Phase 7),
plantuml (feat-185-uc-diagrams Phase 120), and diagram (feat-207-reference-graph Phase 120) sections)."""

import difflib
import json
import os
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

import pydantic_core

from biz.dfch.specmgr import _envregistry
from biz.dfch.specmgr.feat.tools._paths import DEFAULT_FEAT_DIR, FEAT_DIR_ENV_VAR
from biz.dfch.specmgr.general.resources.config import config_info
from biz.dfch.specmgr.general.tools._diagram_config import ENV_VAR_DIAGRAM_MAX_TITLE
from biz.dfch.specmgr.general.tools._doc_paths import DEFAULT_DOCS_ROOT, DOCS_DIR_ENV_VAR

#: The shared domain-name source (feat-125-domain-lists Phase 4, REQ-008):
#: ``ALL_DOMAINS`` -- all document domains this resource must report on
#: (REQ-001) -- and ``WHOLE_BODY_NO_FEAT_DOMAINS`` -- the domains sharing the
#: single SPECMGR_DOCS_DIR root env var.
from biz.dfch.specmgr.general.tools._domains import ALL_DOMAINS as _REGISTRY_ALL_DOMAINS
from biz.dfch.specmgr.general.tools._domains import WHOLE_BODY_NO_FEAT_DOMAINS as _REGISTRY_NO_FEAT_DOMAINS
from biz.dfch.specmgr.general.tools._domains import integrated_domains
from biz.dfch.specmgr.general.tools._embedding import SIMILARITY_DISABLED_ENV_VAR, SIMILARITY_MODEL_NAME
from biz.dfch.specmgr.general.tools._startup_warmup import FEAT_WARMUP_DISABLED_ENV_VAR
from biz.dfch.specmgr.models import ConfigInfo, SimilarityConfig

#: feat-275-svg Task 130.110: the resource reports the registry minus the domains pending for the
#: ``config`` integration group (``svg`` until Task 160.130), so both sets are derived that way.
ALL_DOMAINS = integrated_domains("config", _REGISTRY_ALL_DOMAINS)
WHOLE_BODY_NO_FEAT_DOMAINS = integrated_domains("config", _REGISTRY_NO_FEAT_DOMAINS)

#: The env vars this resource is allowed to read/report on at all.
_KNOWN_ENV_VARS = {FEAT_DIR_ENV_VAR, DOCS_DIR_ENV_VAR}


class TestConfigResource(unittest.TestCase):
    """Tests for the `config_info` resource function (`specmgr://config`)."""

    def test_returns_config_info(self):
        """The resource must return a `ConfigInfo` instance."""
        result = config_info()
        self.assertIsInstance(result, ConfigInfo)

    def test_all_domains_present(self):
        """ACC-001: every one of the domains must have an entry."""
        result = config_info()
        self.assertEqual(set(result.domains.keys()), set(ALL_DOMAINS))

    def test_every_domain_has_non_empty_base_dir_and_env_var(self):
        """Every domain's `base_dir`/`env_var` must be non-empty strings."""
        result = config_info()
        for domain, cfg in result.domains.items():
            with self.subTest(domain=domain):
                self.assertTrue(cfg.base_dir.strip())
                self.assertTrue(cfg.env_var.strip())

    def test_base_dir_values_are_absolute(self):
        """ACC-001: `base_dir` must be resolved to an absolute path for every domain."""
        result = config_info()
        for domain, cfg in result.domains.items():
            with self.subTest(domain=domain):
                self.assertTrue(Path(cfg.base_dir).is_absolute(), f"{domain}'s base_dir is not absolute")

    def test_feat_has_its_own_env_var(self):
        """`feat` reports its own dedicated env var, not the shared one."""
        result = config_info()
        self.assertEqual(result.domains["feat"].env_var, FEAT_DIR_ENV_VAR)

    def test_docs_dir_domains_share_env_var(self):
        """The non-feat domains all report the shared `SPECMGR_DOCS_DIR` env var."""
        result = config_info()
        for domain in WHOLE_BODY_NO_FEAT_DOMAINS:
            with self.subTest(domain=domain):
                self.assertEqual(result.domains[domain].env_var, DOCS_DIR_ENV_VAR)

    def test_env_var_set_reflects_controlled_environment(self):
        """`env_var_set` must reflect the actual presence of each domain's own env var."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(FEAT_DIR_ENV_VAR, None)
            os.environ.pop(DOCS_DIR_ENV_VAR, None)

            result = config_info()
            self.assertFalse(result.domains["feat"].env_var_set)
            for domain in WHOLE_BODY_NO_FEAT_DOMAINS:
                self.assertFalse(result.domains[domain].env_var_set, domain)

        with mock.patch.dict(os.environ, {FEAT_DIR_ENV_VAR: "/tmp/custom-feat"}, clear=False):
            self.assertTrue(config_info().domains["feat"].env_var_set)

        with mock.patch.dict(os.environ, {DOCS_DIR_ENV_VAR: "/tmp/custom-docs"}, clear=False):
            result = config_info()
            for domain in WHOLE_BODY_NO_FEAT_DOMAINS:
                with self.subTest(domain=domain):
                    self.assertTrue(result.domains[domain].env_var_set)

    def test_env_var_set_counts_a_set_but_empty_value_as_set(self):
        """The two base-dir env vars' presence checks read through the registry's raw ``get``
        accessor (feat-208 Phase 120): a set-but-empty value still reports ``env_var_set`` as
        True (the ``None``-vs-``""`` distinction preserved), while the resolved ``base_dir``
        falls back to the default (the ``empty_falls_back_to_default`` flag) -- the two
        distinctions must not bleed into each other."""
        with mock.patch.dict(
            os.environ,
            {FEAT_DIR_ENV_VAR: "", DOCS_DIR_ENV_VAR: ""},
            clear=False,
        ):
            result = config_info()

        self.assertTrue(result.domains["feat"].env_var_set)
        self.assertEqual(result.domains["feat"].base_dir, str(DEFAULT_FEAT_DIR.resolve()))
        for domain in WHOLE_BODY_NO_FEAT_DOMAINS:
            with self.subTest(domain=domain):
                self.assertTrue(result.domains[domain].env_var_set)
                # feat-245 (REQ-003): the omitted-language base-dir resolution targets the sharded
                # ``docs/<type>/en/`` directory (no flat-EN special case any more).
                self.assertEqual(result.domains[domain].base_dir, str((DEFAULT_DOCS_ROOT / domain / "en").resolve()))


class TestConfigResourceNonDisclosure(unittest.TestCase):
    """ACC-002: `specmgr://config` must never disclose unrelated env var values."""

    def test_unrelated_secret_env_var_never_appears_in_payload(self):
        """Setting a fake secret env var must not leak its value anywhere in the output."""
        secret_value = "super-secret-value-should-never-leak"
        with mock.patch.dict(os.environ, {"SOME_FAKE_TOKEN": secret_value}, clear=False):
            result = config_info()

            as_json = result.model_dump_json()
            as_dict = result.model_dump()

            self.assertNotIn(secret_value, as_json)
            self.assertNotIn(secret_value, json.dumps(as_dict))
            for cfg in result.domains.values():
                self.assertNotIn(secret_value, cfg.base_dir)
                self.assertNotIn(secret_value, cfg.env_var)

    def test_only_known_env_vars_are_ever_reported_as_env_var_field(self):
        """Every domain's `env_var` field must be one of the known `SPECMGR_*_DIR` names."""
        result = config_info()
        for domain, cfg in result.domains.items():
            with self.subTest(domain=domain):
                self.assertIn(cfg.env_var, _KNOWN_ENV_VARS)

    def test_fake_pat_env_var_never_appears(self):
        """A fake PAT-shaped env var must not leak into the payload either."""
        fake_pat = "ghp_ThisLooksLikeARealPersonalAccessTokenXYZ123"
        with mock.patch.dict(os.environ, {"SPECMGR_FAKE_PAT": fake_pat}, clear=False):
            result = config_info()
            as_json = result.model_dump_json()
            self.assertNotIn(fake_pat, as_json)


class TestConfigResourceSimilarity(unittest.TestCase):
    """The static ``similarity`` section (feat-134 Phase 7, REQ-013/ACC-018).

    ``specmgr://config`` reports the similarity feature's static
    install/runtime configuration -- extra installed?, opt-out flag set?,
    model name, resolved cache directory -- without ever importing
    ``fastembed`` or creating any directory (the resource's own
    side-effect-free contract, ACC-018). The section is static
    configuration only: the tools' own dynamic availability is their
    structured ``{available, reason, message}`` result, deliberately not
    part of this payload.
    """

    def test_returns_a_similarity_config(self):
        """The payload must carry a `SimilarityConfig` section."""
        result = config_info()
        self.assertIsInstance(result.similarity, SimilarityConfig)

    def test_extra_installed_reports_true_when_fastembed_spec_found(self):
        """ACC-018 matrix: the `similarity` extra installed -> `extra_installed` is True (spec lookup only)."""
        with mock.patch("biz.dfch.specmgr.general.resources.config.find_spec", return_value=object()):
            self.assertTrue(config_info().similarity.extra_installed)

    def test_extra_not_installed_reports_false_when_fastembed_spec_missing(self):
        """ACC-018 matrix: the `similarity` extra not installed -> `extra_installed` is False."""
        with mock.patch("biz.dfch.specmgr.general.resources.config.find_spec", return_value=None):
            self.assertFalse(config_info().similarity.extra_installed)

    def test_disabled_flag_unset_reports_false(self):
        """ACC-018 matrix: `SPECMGR_SIMILARITY_DISABLED` absent -> `disabled` is False."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(SIMILARITY_DISABLED_ENV_VAR, None)
            self.assertFalse(config_info().similarity.disabled)

    def test_disabled_flag_set_reports_true(self):
        """ACC-018 matrix: `SPECMGR_SIMILARITY_DISABLED` present (any value) -> `disabled` is True."""
        with mock.patch.dict(os.environ, {SIMILARITY_DISABLED_ENV_VAR: "1"}, clear=False):
            self.assertTrue(config_info().similarity.disabled)

    def test_model_name_is_the_shared_constant(self):
        """ACC-020: `model_name` must be the shared `SIMILARITY_MODEL_NAME` constant (no duplicated literal)."""
        result = config_info()
        self.assertEqual(result.similarity.model_name, SIMILARITY_MODEL_NAME)
        self.assertEqual(result.similarity.model_name, "BAAI/bge-small-en-v1.5")

    def test_cache_dir_defaults_to_tempdir_when_unset(self):
        """ACC-018: `FASTEMBED_CACHE_PATH` unset -> the resolved `<tempdir>/fastembed_cache` default."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FASTEMBED_CACHE_PATH", None)
            expected = str((Path(tempfile.gettempdir()) / "fastembed_cache").resolve())
            self.assertEqual(config_info().similarity.cache_dir, expected)

    def test_cache_dir_uses_fastembed_cache_path_when_set(self):
        """ACC-018: `FASTEMBED_CACHE_PATH` set -> that path resolved to absolute, never created by the read."""
        with tempfile.TemporaryDirectory() as tmp:
            target = str(Path(tmp) / "not-created-by-config-read")
            with mock.patch.dict(os.environ, {"FASTEMBED_CACHE_PATH": target}, clear=False):
                result = config_info()
            self.assertEqual(result.similarity.cache_dir, str(Path(target).resolve()))
            self.assertFalse(
                Path(result.similarity.cache_dir).exists(),
                "reading specmgr://config must never create the cache directory",
            )

    def test_cache_dir_set_but_empty_falls_back_to_default(self):
        """The one documented deviation from `fastembed.common.utils.define_cache_dir` (which would treat `""` as CWD): a set-but-empty `FASTEMBED_CACHE_PATH` falls back to the resolved `<tempdir>/fastembed_cache` default (the plan's Decisions Made entry, feat-134 Phase 7)."""
        with mock.patch.dict(os.environ, {"FASTEMBED_CACHE_PATH": ""}, clear=False):
            expected = str((Path(tempfile.gettempdir()) / "fastembed_cache").resolve())
            self.assertEqual(config_info().similarity.cache_dir, expected)

    def test_disabled_flag_set_reports_true_for_empty_and_zero_values(self):
        """The presence-based contract, symmetric with the tool-side pin (`test__embedding.py`'s `test_disabled_flag_is_presence_based_not_truthy`, which asserts the values `""`/`"0"` too): a `SPECMGR_SIMILARITY_DISABLED` of `""` or `"0"` also reports `disabled` as True."""
        for value in ("", "0"):
            with self.subTest(value=value):
                with mock.patch.dict(os.environ, {SIMILARITY_DISABLED_ENV_VAR: value}, clear=False):
                    self.assertTrue(config_info().similarity.disabled)

    def test_config_info_never_imports_fastembed(self):
        """ACC-018: `config_info()` must leave `sys.modules` byte-identical (no import at all, `fastembed` in particular)."""
        self.assertNotIn("fastembed", sys.modules, "fastembed must not already be imported by the test suite here")

        before = set(sys.modules)
        config_info()
        after = set(sys.modules)

        self.assertEqual(after, before, "config_info() must not import any module (side-effect-free)")
        self.assertNotIn("fastembed", sys.modules)


class TestConfigResourceFeatWarmup(unittest.TestCase):
    """The top-level ``feat_warmup_disabled`` flag (feat-187-list-feat-timeout, Task 110.120).

    The presence-based ``SPECMGR_FEAT_WARMUP_DISABLED`` opt-out flag is
    reported the same way as ``SimilarityConfig.disabled``: presence only,
    never the value. The read goes through the central env-var registry's
    raw accessor (feat-208 Phase 130), so a set-but-empty value still
    reports ``True`` (the ``None``-vs-``""`` distinction preserved).
    """

    def test_feat_warmup_disabled_flag_unset_reports_false(self):
        """ACC matrix: ``SPECMGR_FEAT_WARMUP_DISABLED`` absent -> ``feat_warmup_disabled`` is False."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(FEAT_WARMUP_DISABLED_ENV_VAR, None)
            self.assertFalse(config_info().feat_warmup_disabled)

    def test_feat_warmup_disabled_flag_set_reports_true(self):
        """ACC matrix: ``SPECMGR_FEAT_WARMUP_DISABLED`` present (any value) -> ``feat_warmup_disabled`` is True."""
        with mock.patch.dict(os.environ, {FEAT_WARMUP_DISABLED_ENV_VAR: "1"}, clear=False):
            self.assertTrue(config_info().feat_warmup_disabled)

    def test_feat_warmup_disabled_set_but_empty_reports_true(self):
        """feat-208 Phase 130: the presence check reads the registry's raw ``get`` accessor, so a
        set-but-empty ``SPECMGR_FEAT_WARMUP_DISABLED`` still counts as set (``""`` is reported
        ``True``, exactly as the pre-migration ``os.environ.get(name) is not None`` did)."""
        with mock.patch.dict(os.environ, {FEAT_WARMUP_DISABLED_ENV_VAR: ""}, clear=False):
            self.assertTrue(config_info().feat_warmup_disabled)


class TestConfigResourcePlantuml(unittest.TestCase):
    """The static ``plantuml`` section (feat-185-uc-diagrams Phase 120, rulebook §3.1/§3.2).

    ``specmgr://config`` reports the PlantUML validation source's static
    configuration -- presence only for the exactly-three source env vars
    (never a value: a jar path, a bin path, or a server URL would be a
    disclosure violation, REQ-002's own contract) plus ``selected``, the
    first-set-wins selection over them (``"none"`` when all unset). The
    section is static configuration only: whether the selected source
    answers its canary right now is the ``validate_plantuml`` tool's own
    ``source_state``/``available`` result, deliberately not part of this
    payload.
    """

    def test_returns_a_plantuml_config_with_the_frozen_shape(self):
        """The payload must carry a plantuml section with exactly the frozen shape: three {set: bool}
        sources plus the closed selected vocabulary."""
        from biz.dfch.specmgr.models import PlantumlConfig

        result = config_info()
        self.assertIsInstance(result.plantuml, PlantumlConfig)
        self.assertEqual(
            set(result.plantuml.model_dump()),
            {"jar", "bin", "url", "selected"},
        )
        for source in ("jar", "bin", "url"):
            with self.subTest(source=source):
                self.assertEqual(set(getattr(result.plantuml, source).model_dump()), {"set"})
                self.assertIsInstance(getattr(result.plantuml, source).set, bool)
        self.assertIn(result.plantuml.selected, ("jar", "bin", "url", "none"))

    def test_all_unset_selects_none(self):
        """All three vars absent: every {set} is False and selected is "none" (the structure-only floor)."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPECMGR_PLANTUML_JAR", None)
            os.environ.pop("SPECMGR_PLANTUML_BIN", None)
            os.environ.pop("SPECMGR_PLANTUML_URL", None)
            result = config_info()

        self.assertFalse(result.plantuml.jar.set)
        self.assertFalse(result.plantuml.bin.set)
        self.assertFalse(result.plantuml.url.set)
        self.assertEqual(result.plantuml.selected, "none")

    def test_first_set_wins_over_the_frozen_order(self):
        """selected must follow the §3.2 order JAR -> BIN -> URL, first set wins (matrix)."""
        cases = [
            # (jar, bin, url) -> selected
            ((True, False, False), "jar"),
            ((True, True, True), "jar"),
            ((False, True, False), "bin"),
            ((False, True, True), "bin"),
            ((False, False, True), "url"),
        ]
        for (jar, bin_, url), expected in cases:
            with self.subTest(jar=jar, bin=bin_, url=url):
                env = {}
                if jar:
                    env["SPECMGR_PLANTUML_JAR"] = "/some/plantuml.jar"
                if bin_:
                    env["SPECMGR_PLANTUML_BIN"] = "/some/plantuml-adapter"
                if url:
                    env["SPECMGR_PLANTUML_URL"] = "http://localhost:8080"
                with mock.patch.dict(os.environ, env, clear=False):
                    os.environ.pop("SPECMGR_PLANTUML_JAR", None)
                    os.environ.pop("SPECMGR_PLANTUML_BIN", None)
                    os.environ.pop("SPECMGR_PLANTUML_URL", None)
                    os.environ.update(env)
                    result = config_info()
                self.assertEqual(result.plantuml.selected, expected)
                self.assertEqual(result.plantuml.jar.set, jar)
                self.assertEqual(result.plantuml.bin.set, bin_)
                self.assertEqual(result.plantuml.url.set, url)

    def test_set_but_empty_counts_as_set(self):
        """Presence-based: a set-but-empty value still counts (the chain's own strictness rule selects
        it, then probes it as misconfigured -- the section reports the presence only)."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SPECMGR_PLANTUML_JAR", None)
            os.environ.pop("SPECMGR_PLANTUML_BIN", None)
            os.environ.pop("SPECMGR_PLANTUML_URL", None)
            os.environ["SPECMGR_PLANTUML_JAR"] = ""
            result = config_info()

        self.assertTrue(result.plantuml.jar.set)
        self.assertEqual(result.plantuml.selected, "jar")

    def test_source_values_never_appear_in_the_payload(self):
        """REQ-002 (the resource's own no-disclosure contract, extended to the plantuml section):
        the values of the three vars (a jar path, a bin path, or a server URL) must never leak."""
        secret_jar = "/secrets/plantuml.jar-should-never-leak"
        secret_bin = "/secrets/plantuml-adapter-should-never-leak"
        secret_url = "http://secrets.internal:8080/should-never-leak"
        with mock.patch.dict(
            os.environ,
            {
                "SPECMGR_PLANTUML_JAR": secret_jar,
                "SPECMGR_PLANTUML_BIN": secret_bin,
                "SPECMGR_PLANTUML_URL": secret_url,
            },
            clear=False,
        ):
            result = config_info()
            as_json = result.model_dump_json()

        for secret in (secret_jar, secret_bin, secret_url):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, as_json)


class TestConfigResourceDiagram(unittest.TestCase):
    """The static ``diagram`` section (feat-207-reference-graph Phase 120, REQ-010, rulebook §5).

    ``specmgr://config`` reports the ``SPECMGR_DIAGRAM_MAX_TITLE``
    reference-graph label limit's status: **presence only** for the env
    value (never the raw value -- the resource's own no-disclosure
    contract, feat-51-mcp-cwd REQ-002), the shared helper's validity flag,
    the frozen default (40), and ``resolved`` -- a DERIVED value, the
    effective limit the reference-graph tools render with (40 when unset
    or set-but-invalid, the set int otherwise -- the ``base_dir``/
    ``cache_dir`` resolved-value precedent).
    """

    def test_returns_a_diagram_config_with_the_frozen_shape(self):
        """The payload must carry a diagram section with exactly the frozen shape: set/valid/
        default/resolved, the default the frozen 40."""
        from biz.dfch.specmgr.models import DiagramConfig

        result = config_info()
        self.assertIsInstance(result.diagram, DiagramConfig)
        self.assertEqual(set(result.diagram.model_dump()), {"set", "valid", "default", "resolved"})
        self.assertIsInstance(result.diagram.set, bool)
        self.assertIsInstance(result.diagram.valid, bool)
        self.assertIsInstance(result.diagram.default, int)
        self.assertIsInstance(result.diagram.resolved, int)
        self.assertEqual(result.diagram.default, 40)

    def test_unset_reports_the_default_resolved_and_valid(self):
        """The helper's own contract (Phase 110): unset => (40, True)."""
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(ENV_VAR_DIAGRAM_MAX_TITLE, None)
            result = config_info()

        self.assertFalse(result.diagram.set)
        self.assertTrue(result.diagram.valid)
        self.assertEqual(result.diagram.resolved, 40)

    def test_a_valid_set_value_is_the_resolved_one(self):
        """A valid int N => set=True, valid=True, resolved=N (the helper's (N, True))."""
        for value, expected in (("1", 1), ("12", 12), ("40", 40), ("999", 999)):
            with self.subTest(value=value):
                with mock.patch.dict(os.environ, {ENV_VAR_DIAGRAM_MAX_TITLE: value}, clear=False):
                    result = config_info()
                self.assertTrue(result.diagram.set)
                self.assertTrue(result.diagram.valid)
                self.assertEqual(result.diagram.resolved, expected)

    def test_a_set_but_invalid_value_falls_back_with_the_invalid_flag(self):
        """Set-but-invalid (empty, non-int, or < 1) => set=True, valid=False, resolved=40 (the
        helper's (40, False))."""
        for value in ("", "abc", "0", "-5", "3.5"):
            with self.subTest(value=value):
                with mock.patch.dict(os.environ, {ENV_VAR_DIAGRAM_MAX_TITLE: value}, clear=False):
                    result = config_info()
                self.assertTrue(result.diagram.set)
                self.assertFalse(result.diagram.valid)
                self.assertEqual(result.diagram.resolved, 40)

    def test_a_set_but_invalid_raw_value_never_appears_in_the_payload(self):
        """REQ-002 (the resource's own no-disclosure contract, extended to the diagram section):
        the raw env value (a string when set-but-invalid) must never leak into the payload --
        only its presence (set), validity (valid), and the derived effective limit (resolved)."""
        raw = "definitely-not-a-number-should-never-leak"
        with mock.patch.dict(os.environ, {ENV_VAR_DIAGRAM_MAX_TITLE: raw}, clear=False):
            result = config_info()
            as_json = result.model_dump_json()

        self.assertNotIn(raw, as_json)
        self.assertTrue(result.diagram.set)
        self.assertFalse(result.diagram.valid)
        self.assertEqual(result.diagram.resolved, 40)


#: The post-sharding ``specmgr://config`` golden fixture (feat-245 Phase 125, Task 125.120, REQ-003):
#: the resource's exact JSON payload captured AFTER the sharded layout landed (the thirteen
#: SPECMGR_DOCS_DIR domains' ``base_dir`` now ``docs/<type>/en``), under the same controlled
#: conditions documented in ``tests/fixtures/config-golden/README.md`` -- the live comparison
#: target of ``TestConfigGoldenIdentity``.
_CONFIG_GOLDEN_POST_SHARDING_FIXTURE = (
    Path(__file__).resolve().parents[2] / "fixtures" / "config-golden" / "specmgr-config.post-sharding.json"
)

#: The immutable feat-208 pre-migration provenance baseline (feat-208 Task 110.115, REQ-005/ACC-005):
#: the resource's exact JSON payload captured before feat-208's read-site migration, documenting the
#: captured-BEFORE state that proved that migration changed no observable behaviour. It is kept as
#: found -- never regenerated or renamed -- and is NOT a live comparison target any more: feat-245's
#: sharding is an intended observable change (the thirteen ``base_dir`` values gain the ``/en``
#: suffix), captured in the post-sharding fixture above.
_CONFIG_GOLDEN_PRE_MIGRATION_FIXTURE = (
    Path(__file__).resolve().parents[2] / "fixtures" / "config-golden" / "specmgr-config.pre-migration.json"
)


class TestConfigGoldenIdentity(unittest.TestCase):
    """feat-208 Task 140.120 (REQ-005, ACC-005) as re-based by feat-245 Task 125.120 (REQ-003): the
    live ``specmgr://config`` output is byte-identical to the post-sharding golden fixture once the
    temp-dir prefixes are normalized.

    The golden was captured under a fresh temp-dir CWD with none of the 13 registered env vars set
    (``tests/fixtures/config-golden/README.md``); this test re-runs the same capture procedure
    against the current code and requires byte-identity after normalizing exactly the two
    machine-dependent locations -- the CWD prefix on each side (derived from each side's own
    payload -- the fixture for the golden, the re-captured result for the current text; the
    payload's ``base_dir`` values are resolved paths, so a raw tempdir path is not a substring of
    them on symlinked tempdirs, e.g. macOS's ``/var`` -> ``/private/var``) and each side's own
    ``similarity.cache_dir`` value (the process temp dir, read out of the payload, never
    string-guessed). The comparison is against the POST-SHARDING fixture (feat-245): the feat-208
    pre-migration fixture stays an immutable provenance baseline and is no longer a live target.
    The test skips when the ``similarity`` extra (``fastembed``) is not installed: the golden pins
    ``similarity.extra_installed=true`` (the README's capture precondition), so a base- or mcp-only
    venv would fail with a byte-diff that reads like a layout defect rather than an environment
    mismatch.
    """

    @unittest.skipUnless(
        find_spec("fastembed") is not None,
        "the golden pins similarity.extra_installed=true; it requires the similarity extra "
        "(tests/fixtures/config-golden/README.md capture precondition)",
    )
    def test_live_output_is_byte_identical_to_the_post_sharding_golden(self):
        """Re-capture ``config_info()`` through the mcp SDK's own resource serialization path under
        the golden's controlled conditions (fresh temp-dir CWD, every registered env var popped),
        normalize both temp-dir locations on both sides, and require byte-identity with the
        post-sharding fixture."""
        golden_text = _CONFIG_GOLDEN_POST_SHARDING_FIXTURE.read_text(encoding="utf-8")
        golden = json.loads(golden_text)
        # The capture's CWD prefix T0, derived from the fixture itself (the default req dir is
        # <CWD>/docs/req/en, so the prefix sits three levels above it).
        t0 = str(Path(golden["domains"]["req"]["base_dir"]).parent.parent.parent)
        # The golden's own cache-dir value (the capture process's temp dir, not T0).
        golden_cache_dir = golden["similarity"]["cache_dir"]

        original_cwd = os.getcwd()
        # Save+pop every registered name plus the cli-owned 14th var by its literal name: this
        # module's import chain (config -> server -> the domain packages) registers the 13
        # non-cli vars but never imports cli, so a worker that did not also run
        # tests/test_cli.py holds SPECMGR_TESTS_NO_DOTENV only from the explicit literal below
        # -- it is what makes the save/pop set complete in every worker (dict.fromkeys dedupes
        # it when the registry already carries it); the same environment handling as the
        # capture script. config_info() never reads that one, so it cannot affect the payload
        # either way.
        env_names = [entry.name for entry in _envregistry.all_vars()] + ["SPECMGR_TESTS_NO_DOTENV"]
        saved_env: dict[str, str | None] = {name: os.environ.get(name) for name in dict.fromkeys(env_names)}
        for name in saved_env:
            os.environ.pop(name, None)
        try:
            with tempfile.TemporaryDirectory() as t1:
                os.chdir(t1)
                result = config_info()
                # The mcp SDK's own resource serialization path (FunctionResource.read for a
                # non-str return; the fixture's README documents the exact call).
                current_text = pydantic_core.to_json(result, fallback=str, indent=2).decode()
        finally:
            os.chdir(original_cwd)
            for name, old_value in saved_env.items():
                if old_value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = old_value

        current_cache_dir = result.similarity.cache_dir
        # The current text's CWD prefix, derived from the payload itself the same way t0 is (the
        # default req dir is <CWD>/docs/req/en, so the prefix sits three levels above it): the
        # payload's base_dir values are resolved paths, so the raw tempdir path t1 is not a
        # substring of them on symlinked tempdirs (macOS /var -> /private/var, some containers).
        t1_resolved = str(Path(result.domains["req"].base_dir).parent.parent.parent)

        # Normalize both sides: each side's own cache-dir value becomes one common token, then
        # each side's own CWD prefix (t0 in the golden, t1_resolved in the current text) becomes
        # a second common token. The two locations are disjoint and the tokens appear nowhere
        # else in the payload, so the replacement order cannot corrupt the other.
        normalized_golden = golden_text.replace(golden_cache_dir, "@@CACHE_DIR@@").replace(t0, "@@CWD@@")
        normalized_current = current_text.replace(current_cache_dir, "@@CACHE_DIR@@").replace(t1_resolved, "@@CWD@@")

        self.assertEqual(
            normalized_current,
            normalized_golden,
            "specmgr://config's live output differs from the post-sharding golden fixture "
            f"{_CONFIG_GOLDEN_POST_SHARDING_FIXTURE} after temp-dir normalization:\n"
            + "\n".join(
                difflib.unified_diff(
                    normalized_golden.splitlines(),
                    normalized_current.splitlines(),
                    fromfile=str(_CONFIG_GOLDEN_POST_SHARDING_FIXTURE),
                    tofile="live config_info() (this run)",
                    lineterm="",
                )
            ),
        )

    def test_the_pre_migration_fixture_stays_the_immutable_captured_before_state(self):
        """feat-208 provenance pin: the pre-migration golden documents the captured-BEFORE state
        that proved feat-208's migration changed no observable behaviour -- its thirteen
        SPECMGR_DOCS_DIR domains' ``base_dir`` values carry NO ``/en`` suffix (the flat-EN layout),
        in contrast to the post-sharding fixture's (feat-245's intended observable change)."""
        pre = json.loads(_CONFIG_GOLDEN_PRE_MIGRATION_FIXTURE.read_text(encoding="utf-8"))
        post = json.loads(_CONFIG_GOLDEN_POST_SHARDING_FIXTURE.read_text(encoding="utf-8"))
        for domain in WHOLE_BODY_NO_FEAT_DOMAINS:
            with self.subTest(domain=domain):
                self.assertNotEqual(Path(pre["domains"][domain]["base_dir"]).name, "en")
                self.assertEqual(Path(post["domains"][domain]["base_dir"]).name, "en")
        with self.subTest(domain="feat"):
            self.assertEqual(
                Path(pre["domains"]["feat"]["base_dir"]).name, Path(post["domains"]["feat"]["base_dir"]).name
            )


if __name__ == "__main__":
    unittest.main()
