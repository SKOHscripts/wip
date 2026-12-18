"""Tests of the holiday table's generator (docs/spec/holidays.md R13), without python-holidays installed. Ported from
Kairos with the same expectations; the test of the committed table is new."""
import datetime
import re
import unittest

import make_holidays as mh


class MakeHolidaysTest(unittest.TestCase):
    def test_a_year_line_is_sorted_unique_and_of_that_year(self):
        """holidays R13: a year line holds that year's dates only, sorted and without duplicates."""
        dates = [datetime.date(2026, 12, 25), datetime.date(2026, 1, 1), datetime.date(2026, 1, 1), datetime.date(2027, 1, 1)]
        self.assertEqual("2026 0101 1225", mh.year_line(2026, dates))
        self.assertEqual("2025", mh.year_line(2025, dates))

    def test_render_lists_every_country_in_order(self):
        """holidays R13: the file names the source version and lists the 13 countries in order."""
        table = {code: ["2026 0101"] for code in mh.COUNTRIES}
        text = mh.render(table, "python-holidays 9.9")
        self.assertIn('const val SOURCE = "python-holidays 9.9"', text)
        positions = [text.index('"%s" to """' % code) for code in mh.COUNTRIES]
        self.assertEqual(sorted(positions), positions)

    def test_an_unknown_country_is_refused(self):
        """holidays R13: a country outside the 13 is refused."""
        table = {code: [] for code in mh.COUNTRIES}
        table["XX"] = []
        with self.assertRaises(ValueError):
            mh.render(table, "python-holidays 1")

    def test_check_ignores_the_source_version_only(self):
        """holidays R13: --check compares the dates, never the python-holidays version."""
        table = {code: ["2026 0101"] for code in mh.COUNTRIES}
        old = mh.render(table, "python-holidays 1.0")
        self.assertEqual(mh.dates_only(old), mh.dates_only(mh.render(table, "python-holidays 2.0")))
        table["FR"] = ["2026 0101 0714"]
        self.assertNotEqual(mh.dates_only(old), mh.dates_only(mh.render(table, "python-holidays 1.0")))

    def test_the_committed_table_has_every_country_and_year(self):
        """holidays R13: the committed table is the generator's output: every country, every year from FIRST_YEAR to
        LAST_YEAR, each line valid, so rendering it again gives the same file."""
        text = mh.OUT.read_text(encoding="utf-8")
        source = re.search(r'const val SOURCE = "([^"]+)"', text).group(1)
        table = {}
        for code, body in re.findall(r'"([A-Z]{2})" to """\n(.*?)"""', text, re.S):
            table[code] = body.splitlines()
            years = [int(line.split()[0]) for line in table[code]]
            self.assertEqual(list(range(mh.FIRST_YEAR, mh.LAST_YEAR + 1)), years, code)
            for line in table[code]:
                year, *days = line.split()
                dates = [datetime.date(int(year), int(d[:2]), int(d[2:])) for d in days]
                self.assertEqual(line, mh.year_line(int(year), dates), code)
        self.assertEqual(mh.COUNTRIES, list(table))
        self.assertEqual(text, mh.render(table, source))


if __name__ == "__main__":
    unittest.main()
