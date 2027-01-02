import importlib.util
import json
import pathlib
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "sovereign"
import sys
sys.path.insert(0, str(ROOT))
from executor import prepare, execute_read

class ExecutorTests(unittest.TestCase):
    def test_rejects_unknown_repo(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "inventory.json"
            p.write_text(json.dumps({"repositories": []}))
            with self.assertRaises(PermissionError):
                prepare({"type": "read", "repository": "unknown", "estimated_cost_usd": 0}, p)
    def test_safe_read(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "inventory.json"
            p.write_text(json.dumps({"repositories": [{"name": "owner/repo", "archived": False}]}))
            self.assertEqual(prepare({"type": "read", "repository": "owner/repo", "estimated_cost_usd": 0}, p)["status"], "authorized_for_external_executor")
    def test_metadata_execution(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            p = root / "inventory.json"
            p.write_text(json.dumps({"repositories": [{"name": "owner/repo"}]}))
            (root / "example.txt").write_text("abc")
            action = {"type": "read", "repository": "owner/repo", "paths": ["example.txt"], "estimated_cost_usd": 0}
            self.assertEqual(execute_read(action, p, root)["files"], [{"path": "example.txt", "bytes": 3}])
            action["paths"] = ["../example.txt"]
            with self.assertRaises(PermissionError):
                execute_read(action, p, root)

if __name__ == "__main__":
    unittest.main()
