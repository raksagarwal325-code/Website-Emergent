import re
import unittest

from catalogue_search import catalogue_search_filter, equivalent_sku_pattern, resolve_catalogue_query


class CatalogueSearchUnitTests(unittest.TestCase):
    def test_common_chandelier_typos_resolve_to_one_verified_term(self):
        for typo in ("chandlier", "chandeliar", "chandalier", "chandeller"):
            self.assertEqual(resolve_catalogue_query(typo), ("chandelier", "chandelier"))

    def test_query_is_trimmed_lowercased_and_regex_escaped(self):
        resolved, suggestion = resolve_catalogue_query("  SGE-CH-(007)  ")
        self.assertEqual(resolved, "sge-ch-(007)")
        self.assertIsNone(suggestion)
        clauses = catalogue_search_filter(resolved)
        sku_pattern = clauses[1]["sku"]["$regex"]
        self.assertEqual(sku_pattern, r"sge\-ch\-\(007\)")

    def test_numeric_sku_search_accepts_compact_and_pasted_formats(self):
        for query in ("tl015", "tl-015", "TL 015", "sgetl015", "SGE – TL‑015"):
            with self.subTest(query=query):
                resolved, suggestion = resolve_catalogue_query(query)
                self.assertIsNone(suggestion)
                sku_filter = catalogue_search_filter(resolved)[1]["sku"]["$regex"]
                exact_sku = equivalent_sku_pattern(resolved)
                for sku in ("SGE-TL-015", "TL-015", "SGE-TL015"):
                    self.assertRegex(sku, re.compile(sku_filter, re.IGNORECASE))
                    self.assertRegex(sku, re.compile(exact_sku, re.IGNORECASE))

    def test_compact_match_does_not_include_nearby_skus(self):
        sku_filter = catalogue_search_filter("tl015")[1]["sku"]["$regex"]
        for sku in ("SGE-TL-0150", "SGE-TL-016", "SGE-WL-015", "SGE-TL-015-ALT"):
            with self.subTest(sku=sku):
                self.assertNotRegex(sku, re.compile(sku_filter, re.IGNORECASE))

    def test_colour_search_uses_name_tags_and_colour_specs_not_description(self):
        clauses = catalogue_search_filter("red")
        fields = {next(iter(clause)) for clause in clauses}
        self.assertIn("name", fields)
        self.assertIn("tags", fields)
        self.assertIn("specs.Glass Colour", fields)
        self.assertNotIn("description", fields)
        self.assertNotIn("short_description", fields)

    def test_non_colour_search_keeps_description_recovery(self):
        fields = {next(iter(clause)) for clause in catalogue_search_filter("lotus")}
        self.assertIn("description", fields)
        self.assertIn("short_description", fields)


if __name__ == "__main__":
    unittest.main()
