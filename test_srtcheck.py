import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from srtcheck import check, main


def cue(i, start, end):
    return f"{i}\n00:00:{start:02},000 --> 00:00:{end:02},000\nПривет!\n\n"


class Tests(unittest.TestCase):
    def test_adjacent(self):
        text = "\ufeff" + cue(1, 0, 1) + cue(2, 1, 2)
        self.assertEqual(check(text.replace("\n", "\r\n"), 1000), [])

    def test_nested(self):
        issues = check(cue(1, 0, 9) + cue(2, 1, 2) + cue(3, 5, 6))
        self.assertEqual([(i["line"], i["other_line"], i["overlap_ms"])
                          for i in issues], [(6, 2, 1000), (10, 2, 1000)])

    def test_order(self):
        self.assertEqual([i["code"] for i in check(cue(1, 5, 6) + cue(2, 1, 2))],
                         ["out-of-order"])

    def test_duration(self):
        issues = check(cue(1, 0, 1) + cue(2, 2, 2), 1001)
        self.assertEqual([i["code"] for i in issues], ["short", "nonpositive-duration"])

    def test_invalid(self):
        for text, code in [("", "empty"), ("1", "bad-timing"),
                           (cue(1, 60, 61), "bad-timing"),
                           (cue(2, 1, 2), "bad-index"),
                           (cue(1, 1, 2).split("Привет")[0], "missing-text"),
                           (cue(1, 1, 2).rstrip() + "\n" + cue(2, 2, 3), "missing-separator")]:
            self.assertEqual(check(text)[0]["code"], code)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out:
            path = Path(folder) / "test.srt"
            path.write_text(cue(1, 1, 1), encoding="utf-8")
            self.assertEqual(main(["--json", str(path), str(path) + ".missing"]), 2)
            self.assertEqual(json.loads(out.getvalue())[0]["issues"][0]["line"], 2)
            self.assertNotIn("Привет", out.getvalue())
