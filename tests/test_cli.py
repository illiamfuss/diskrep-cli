import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from diskrep.cli import main


def run(argv):
    out, err = StringIO(), StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTest(unittest.TestCase):
    def _tree(self, tmp):
        root = Path(tmp)
        (root / "cache").mkdir()
        (root / "cache" / "blob.bin").write_bytes(b"x" * 64)
        return root

    def test_table_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._tree(tmp)
            code, out, _ = run([tmp, "--min-mb", "0"])
            self.assertEqual(code, 0)
            self.assertIn("SIZE(MB)", out)
            self.assertIn("cache", out)

    def test_json_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._tree(tmp)
            code, out, _ = run([tmp, "--min-mb", "0", "--json"])
            self.assertEqual(code, 0)
            payload = json.loads(out)
            self.assertEqual(payload["total_bytes"], 64)

    def test_threshold_hides_small_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._tree(tmp)
            code, out, _ = run([tmp, "--min-mb", "50"])
            self.assertEqual(code, 0)
            self.assertIn("no entry at or above", out)

    def test_missing_root(self):
        code, _, err = run(["/nonexistent-diskrep-root"])
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)

    def test_top_zero_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with redirect_stderr(StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    main([tmp, "--top", "0"])
            self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
