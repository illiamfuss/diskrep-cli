import tempfile
import unittest
from contextlib import redirect_stderr
from io import StringIO

from diskrep.cli import main


class ThresholdGuardTest(unittest.TestCase):
    def test_negative_min_mb_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            buffer = StringIO()
            with redirect_stderr(buffer):
                with self.assertRaises(SystemExit) as caught:
                    main([tmp, "--min-mb", "-1"])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("--min-mb", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
