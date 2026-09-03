import json
import os
import tempfile
import unittest
from pathlib import Path

from diskrep.report import MB, collect, measure, render_json, render_table


class MeasureTest(unittest.TestCase):
    def test_counts_nested_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a" / "b").mkdir(parents=True)
            (root / "a" / "one.bin").write_bytes(b"x" * 10)
            (root / "a" / "b" / "two.bin").write_bytes(b"y" * 5)
            self.assertEqual(measure(root / "a"), (15, 2))

    def test_symlink_is_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "target"
            target.mkdir()
            (target / "blob.bin").write_bytes(b"z" * 32)
            link = root / "link"
            try:
                link.symlink_to(target, target_is_directory=True)
            except OSError:
                self.skipTest("symlinks unavailable")
            self.assertEqual(measure(link), (0, 0))

    def test_hardlink_counted_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "first.bin"
            first.write_bytes(b"q" * 20)
            try:
                os.link(first, root / "second.bin")
            except OSError:
                self.skipTest("hard links unavailable")
            self.assertEqual(measure(root), (20, 1))


class CollectTest(unittest.TestCase):
    def test_threshold_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "small").mkdir()
            (root / "small" / "f.bin").write_bytes(b"x" * MB)
            (root / "big").mkdir()
            (root / "big" / "f.bin").write_bytes(b"x" * (3 * MB))
            rows = collect(root, min_mb=2, top=5)
            self.assertEqual([row.path for row in rows], [str(root / "big")])
            self.assertEqual(rows[0].files, 1)

    def test_top_zero_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                collect(Path(tmp), top=0)


class RenderTest(unittest.TestCase):
    def _rows(self, root: Path):
        (root / "data").mkdir()
        (root / "data" / "f.bin").write_bytes(b"x" * 8)
        return collect(root, min_mb=0, top=5)

    def test_json_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = json.loads(render_json(self._rows(root), root))
            self.assertEqual(payload["root"], str(root))
            self.assertEqual(payload["total_bytes"], 8)
            self.assertEqual(payload["entries"][0]["files"], 1)

    def test_table_footer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            text = render_table(self._rows(root), 0)
            self.assertIn("SIZE(MB)", text)
            self.assertIn("1 entries", text)


if __name__ == "__main__":
    unittest.main()
