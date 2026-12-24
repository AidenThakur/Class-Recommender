"""Parser checks on small stand-in pages (not copies of the live catalog)."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import scrape_catalog as sc  # noqa: E402

PROGRAMS = """<ul>
<li><a href="preview_program.php?catoid=15&poid=1">Data Science, B.S.</a></li>
<li><a href="preview_program.php?catoid=15&poid=2">Fine Art, B.F.A.</a></li>
<li><a href="preview_program.php?catoid=15&poid=3">Biology, M.S.</a></li>
<li><a href="preview_program.php?catoid=15&poid=4">Mathematics Minor</a></li></ul>"""

COURSES = """<table><tr><td><ul><li><h3>AB 101 - First Course</h3><strong>Units:</strong> <strong>3</strong>
<hr>Study of things.<br><strong>Division:</strong> Lower</li></ul></td></tr>
<tr><td><ul><li><h3>AB 304M - Depth</h3><strong>Units:</strong> <strong>0.5-3</strong><hr>
More things.<br><strong>Requisites:</strong> none</li></ul></td></tr></table>"""

PROGRAM = """<ul><li class="acalog-course"><span><a href="#">AB 101 - First Course</a></span></li>
<li class="acalog-course"><span><a href="#">AB 304M - Depth</a></span></li>
<li class="acalog-course"><span><a href="#">ZZ 999 - Not offered</a></span></li></ul>"""


class ScraperTests(unittest.TestCase):
    def test_only_bachelors(self):
        self.assertEqual([n for n, _ in sc.parse_majors(PROGRAMS)],
                         ["Data Science, B.S.", "Fine Art, B.F.A."])

    def test_courses(self):
        courses = sc.parse_courses(COURSES)
        self.assertEqual(courses["AB 101"]["description"], "Study of things.")
        self.assertEqual(courses["AB 304M"]["units"], "0.5-3")
        self.assertEqual(courses["AB 304M"]["description"], "More things.")

    def test_full_run(self):
        def fake(url):
            if "navoid=2575" in url:
                return PROGRAMS
            if "navoid=2562" in url:
                return COURSES  # same page twice must end the paging
            return PROGRAM

        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(sc, "fetch", fake), \
                 mock.patch.object(sys, "argv", ["x", "--out", tmp]):
                sc.main()
            files = sorted(p.name for p in Path(tmp).iterdir())
            self.assertEqual(files, ["data_science_b.s._descriptions.csv",
                                     "fine_art_b.f.a._descriptions.csv"])


if __name__ == "__main__":
    unittest.main()
