import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        loc = tempfile.TemporaryDirectory()
        self.addCleanup(loc.cleanup)
        self.root = Path(loc.name)
        for name, content in json.loads(Path(__file__).with_name("demo.json").read_text()).items():
            self.put(name, content)

    def put(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_plain_host_inventory_misses_manual_work(self):
        findings = audit.inventory(self.root)["checks"]
        self.assertEqual(findings, {key: 1 for key in (
            "cardano_preview", "provider_sdk_or_config", "auth_header_review",
            "ipfs_review", "possible_webhook_review", "chain_write_or_evaluation"
        )})

    def test_default_does_not_print_paths_or_source(self):
        result = json.dumps(audit.inventory(self.root))
        for rejected in ("migration-notes", "fictional-example-only", "blockfrost.io", "some other vendor"):
            self.assertNotIn(rejected, result)

    def test_explicit_paths_are_relative_and_relevant(self):
        out = audit.inventory(self.root, True)
        self.assertEqual({item["path"] for item in out["findings"]}, {"migration-notes.js"})

    def test_skips_hidden_and_dependencies(self):
        self.put("node_modules/library/ignored.js", "BlockFrostAPI()")
        self.put(".local/ignored.js", "BlockFrostAPI()")
        self.assertEqual(audit.inventory(self.root)["checks"]["provider_sdk_or_config"], 1)

    def test_max_input_and_partial_exit(self):
        self.put("verylarge.js", "x" * (audit.MAX_FILE + 1))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(audit.main([str(self.root)]), 1)
        self.assertTrue(json.loads(out.getvalue())["partial"])

    def test_discovery_limit(self):
        with patch.object(audit, "MAX_ENTRIES", 1):
            self.assertTrue(audit.inventory(self.root)["partial"])

    def test_wrapper_markers_are_not_coverage_proof(self):
        self.put("extra.py", "from service import custom_wrapper")
        self.assertIn("No HTTP calls", audit.inventory(self.root)["scope"])

    def test_ipfs_host_without_other_provider_signal(self):
        self.put("independent.py", "host = 'https://ipfs.blockfrost.io/api/v0'")
        self.assertEqual(audit.inventory(self.root)["checks"]["ipfs_review"], 2)

    def test_invalid_root(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(audit.main([str(self.root / "absent")]), 2)
