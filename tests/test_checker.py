"""Tests for CertVerify."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_CERTIFICATES,
    DEMO_INSTITUTIONS,
    canonical_number,
    lookup_certificate,
    lookup_institution,
    number_parts,
    validate_number,
    verify_certificate,
)


def verified_case(**overrides):
    """A fully matching DEMO certificate to build on."""
    case = {
        "number": "CI-2023-001234",
        "institution": "Central Institute of Technology",
        "holder": "Adaeze Okafor",
        "year": 2023,
    }
    case.update(overrides)
    return case


class TestNumberFormat(unittest.TestCase):
    def test_valid_format_with_hyphens(self):
        valid, _ = validate_number("CI-2023-001234")
        self.assertTrue(valid)

    def test_valid_format_without_hyphens(self):
        valid, _ = validate_number("CI2023001234")
        self.assertTrue(valid)

    def test_valid_format_lowercase_is_accepted(self):
        valid, _ = validate_number("ci-2023-001234")
        self.assertTrue(valid)

    def test_valid_format_with_spaces(self):
        valid, _ = validate_number("  CI - 2023 - 001234  ")
        self.assertTrue(valid)

    def test_invalid_format_too_short(self):
        valid, _ = validate_number("CI-2023-1234")
        self.assertFalse(valid)

    def test_invalid_format_digits_in_code(self):
        valid, _ = validate_number("C1-2023-001234")
        self.assertFalse(valid)

    def test_invalid_format_three_digit_year(self):
        valid, _ = validate_number("CI-023-001234")
        self.assertFalse(valid)

    def test_invalid_format_letters_in_serial(self):
        valid, _ = validate_number("CI-2023-00123A")
        self.assertFalse(valid)

    def test_invalid_format_empty(self):
        valid, note = validate_number("")
        self.assertFalse(valid)
        self.assertIn("No certificate number", note)

    def test_canonical_number(self):
        self.assertEqual(canonical_number("ci2023001234"), "CI-2023-001234")

    def test_number_parts(self):
        self.assertEqual(number_parts("CI-2023-001234"),
                         ("CI", 2023, "001234"))

    def test_number_parts_invalid_returns_none(self):
        self.assertIsNone(number_parts("not-a-number"))


class TestIssuerRegistry(unittest.TestCase):
    def test_known_institution_by_full_name(self):
        inst = lookup_institution("Central Institute of Technology")
        self.assertIsNotNone(inst)
        self.assertEqual(inst.code, "CI")

    def test_known_institution_with_demo_suffix(self):
        inst = lookup_institution("Central Institute of Technology (DEMO)")
        self.assertIsNotNone(inst)
        self.assertEqual(inst.code, "CI")

    def test_known_institution_case_insensitive(self):
        inst = lookup_institution("westfield college of computing")
        self.assertIsNotNone(inst)
        self.assertEqual(inst.code, "WI")

    def test_unknown_institution(self):
        self.assertIsNone(lookup_institution("Crownfield University"))

    def test_empty_institution(self):
        self.assertIsNone(lookup_institution(""))

    def test_all_demo_institutions_are_fictional(self):
        self.assertEqual(len(DEMO_INSTITUTIONS), 4)
        for inst in DEMO_INSTITUTIONS:
            self.assertIn("(DEMO)", inst.name)


class TestRegistryLookup(unittest.TestCase):
    def test_known_certificate_found(self):
        entry = lookup_certificate("CI-2023-001234")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.holder, "Adaeze Okafor")
        self.assertEqual(entry.year, 2023)

    def test_lookup_ignores_case_and_hyphens(self):
        entry = lookup_certificate("ci2023001234")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.holder, "Adaeze Okafor")

    def test_unknown_certificate_not_found(self):
        self.assertIsNone(lookup_certificate("CI-2023-999999"))

    def test_registry_holds_six_demo_certificates(self):
        self.assertEqual(len(DEMO_CERTIFICATES), 6)


class TestVerification(unittest.TestCase):
    def test_verified_demo_certificate(self):
        report = verify_certificate(**verified_case())
        self.assertEqual(report.score, 100)
        self.assertEqual(report.verdict, "VERIFIED")
        self.assertTrue(report.number_valid)
        self.assertTrue(report.issuer_known)
        self.assertIsNotNone(report.registry_entry)

    def test_flagged_demo_certificate(self):
        report = verify_certificate(
            number="ZZ-2099-999999",
            institution="Crownfield University",
            holder="Daniel Cole",
            year=2099,
        )
        self.assertEqual(report.verdict, "LIKELY FAKE")
        self.assertLess(report.score, 30)
        checks = {f.check for f in report.findings}
        self.assertIn("issuer_unknown", checks)
        self.assertIn("registry_miss", checks)
        self.assertIn("future_year", checks)

    def test_holder_mismatch_is_suspicious(self):
        report = verify_certificate(**verified_case(holder="Daniel Cole"))
        self.assertEqual(report.verdict, "SUSPICIOUS")
        checks = {f.check for f in report.findings}
        self.assertIn("holder_mismatch", checks)
        self.assertEqual(report.score, 40)

    def test_holder_match_case_insensitive(self):
        report = verify_certificate(**verified_case(holder="adaeze okafor"))
        self.assertEqual(report.verdict, "VERIFIED")

    def test_year_mismatch_against_registry(self):
        report = verify_certificate(**verified_case(year=2022))
        checks = {f.check for f in report.findings}
        self.assertIn("year_mismatch", checks)
        self.assertEqual(report.verdict, "LIKELY GENUINE")
        self.assertEqual(report.score, 75)

    def test_year_mismatch_against_number_when_not_in_registry(self):
        report = verify_certificate(
            number="CI-2023-999999",
            institution="Central Institute of Technology",
            holder="Adaeze Okafor",
            year=2022,
        )
        checks = {f.check for f in report.findings}
        self.assertIn("year_mismatch", checks)
        self.assertIn("registry_miss", checks)

    def test_year_consistent_when_not_in_registry(self):
        report = verify_certificate(
            number="CI-2023-999999",
            institution="Central Institute of Technology",
            year=2023,
        )
        checks = {f.check for f in report.findings}
        self.assertIn("year_consistent", checks)

    def test_unknown_issuer_is_major_flag(self):
        report = verify_certificate(
            number="CI-2023-001234",
            institution="Crownfield University",
            holder="Adaeze Okafor",
            year=2023,
        )
        checks = {f.check for f in report.findings}
        self.assertIn("issuer_unknown", checks)
        self.assertFalse(report.issuer_known)

    def test_code_mismatch_against_named_institution(self):
        report = verify_certificate(**verified_case(
            institution="Northbridge Institute of Business"))
        checks = {f.check for f in report.findings}
        self.assertIn("code_mismatch", checks)
        self.assertEqual(report.verdict, "LIKELY GENUINE")

    def test_future_year_flagged(self):
        report = verify_certificate(
            number="CI-2099-001234",
            institution="Central Institute of Technology",
            year=2099,
        )
        checks = {f.check for f in report.findings}
        self.assertIn("future_year", checks)

    def test_year_before_founding_flagged(self):
        report = verify_certificate(
            number="CI-1990-001234",
            institution="Central Institute of Technology",
            year=1990,
        )
        checks = {f.check for f in report.findings}
        self.assertIn("before_founding", checks)

    def test_year_before_1900_flagged(self):
        report = verify_certificate(number="CI-1899-001234", year=1899)
        checks = {f.check for f in report.findings}
        self.assertIn("implausible_year", checks)

    def test_empty_input_scores_zero(self):
        report = verify_certificate()
        self.assertEqual(report.score, 0)
        self.assertEqual(report.verdict, "LIKELY FAKE")
        self.assertFalse(report.number_valid)
        checks = {f.check for f in report.findings}
        self.assertIn("no_number", checks)

    def test_number_only_in_registry(self):
        report = verify_certificate(number="CI-2023-001234")
        self.assertEqual(report.verdict, "LIKELY GENUINE")
        self.assertEqual(report.score, 75)
        checks = {f.check for f in report.findings}
        self.assertIn("registry_hit", checks)
        self.assertIn("holder_not_supplied", checks)
        self.assertIn("issuer_not_supplied", checks)

    def test_number_only_not_in_registry(self):
        report = verify_certificate(number="WI-2020-000001")
        self.assertEqual(report.verdict, "SUSPICIOUS")
        self.assertEqual(report.score, 55)
        checks = {f.check for f in report.findings}
        self.assertIn("registry_miss", checks)

    def test_invalid_format_loses_points(self):
        report = verify_certificate(number="BAD-NUMBER")
        checks = {f.check for f in report.findings}
        self.assertIn("number_format", checks)
        self.assertFalse(report.number_valid)
        self.assertEqual(report.verdict, "LIKELY FAKE")

    def test_year_as_string_is_accepted(self):
        report = verify_certificate(**verified_case(year="2023"))
        self.assertEqual(report.verdict, "VERIFIED")

    def test_unparseable_year_is_ignored_with_note(self):
        report = verify_certificate(**verified_case(year="soon"))
        checks = {f.check for f in report.findings}
        self.assertIn("year_unparseable", checks)
        self.assertEqual(report.verdict, "VERIFIED")

    def test_score_never_below_zero(self):
        report = verify_certificate(
            number="ZZ-2099-999999",
            institution="Crownfield University",
            holder="Daniel Cole",
            year=2099,
        )
        self.assertGreaterEqual(report.score, 0)

    def test_score_never_above_100(self):
        report = verify_certificate(**verified_case())
        self.assertLessEqual(report.score, 100)

    def test_every_finding_has_a_detail(self):
        report = verify_certificate(**verified_case())
        for finding in report.findings:
            self.assertTrue(finding.detail)
            self.assertTrue(finding.check)

    def test_advice_always_present(self):
        for case in (verified_case(), {"number": "ZZ-2099-999999"}, {}):
            report = verify_certificate(**case)
            self.assertTrue(report.advice)
            self.assertTrue(any("DEMO" in tip or "issuing institution" in tip
                                for tip in report.advice))


class TestScoringBands(unittest.TestCase):
    def test_verdict_bands(self):
        from checker import _verdict
        self.assertEqual(_verdict(100), "VERIFIED")
        self.assertEqual(_verdict(80), "VERIFIED")
        self.assertEqual(_verdict(79), "LIKELY GENUINE")
        self.assertEqual(_verdict(60), "LIKELY GENUINE")
        self.assertEqual(_verdict(59), "SUSPICIOUS")
        self.assertEqual(_verdict(30), "SUSPICIOUS")
        self.assertEqual(_verdict(29), "LIKELY FAKE")
        self.assertEqual(_verdict(0), "LIKELY FAKE")


if __name__ == "__main__":
    unittest.main()
