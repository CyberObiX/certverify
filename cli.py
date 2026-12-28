"""Command-line interface for CertVerify.

Usage:
    python cli.py --example
    python cli.py --number CI-2023-001234 --institution "Central Institute of Technology" --holder "Adaeze Okafor" --year 2023
    python cli.py --number ZZ-2099-999999 --institution "Crownfield University" --holder "Daniel Cole" --year 2099
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

The certificate number is checked against the documented shape
CC-YYYY-SSSSSS (e.g. CI-2023-001234). The issuer and certificate
registries are fictional DEMO data. This tool does not query any real
institution's records, and a "verified" result here is a demo only —
real verification must come from the issuing institution itself.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    INSTITUTIONS_BY_CODE,
    Report,
    verify_certificate,
)


def _print_report(report: Report) -> None:
    print(f"\nTrust score: {report.score}/100 — {report.verdict}")
    print("=" * 52)
    print(f"Certificate number: {report.number or '(none supplied)'}")
    if report.registry_entry is not None:
        entry = report.registry_entry
        institution = INSTITUTIONS_BY_CODE[entry.institution_code]
        print("DEMO registry match (fictional data):")
        print(f"  Holder: {entry.holder}")
        print(f"  Institution: {institution.name}")
        print(f"  Year issued: {entry.year} | Grade: {entry.grade}")
    for finding in report.findings:
        print(f"[{finding.points:>+3} pts] {finding.check}")
        print(f"         {finding.detail}")
    print("\nWhat to do:")
    for tip in report.advice:
        print(f"  - {tip}")


def _report_json(report: Report) -> dict:
    return {
        "score": report.score,
        "verdict": report.verdict,
        "number": report.number,
        "number_valid": report.number_valid,
        "issuer_known": report.issuer_known,
        "registry_entry": (
            {
                "number": report.registry_entry.number,
                "holder": report.registry_entry.holder,
                "institution_code": report.registry_entry.institution_code,
                "year": report.registry_entry.year,
                "grade": report.registry_entry.grade,
                "demo": True,
            }
            if report.registry_entry is not None
            else None
        ),
        "findings": [
            {"check": f.check, "points": f.points, "detail": f.detail}
            for f in report.findings
        ],
        "advice": report.advice,
    }


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> Report:
    print("Enter the details printed on the certificate. Only the "
          "certificate number is required — leave the rest blank if "
          "unknown.\n")
    print("Number shape: CC-YYYY-SSSSSS, e.g. CI-2023-001234 "
          "(2-letter institution code, 4-digit year, 6-digit serial).\n")
    number = _ask("Certificate number: ")
    institution = _ask("Issuing institution: ")
    holder = _ask("Holder name: ")
    year = _ask("Year issued: ")
    return verify_certificate(
        number=number or None,
        institution=institution or None,
        holder=holder or None,
        year=year or None,
    )


def _example() -> tuple[Report, Report]:
    """One verified DEMO certificate and one flagged DEMO certificate."""
    verified = verify_certificate(
        number="CI-2023-001234",
        institution="Central Institute of Technology",
        holder="Adaeze Okafor",
        year=2023,
    )
    flagged = verify_certificate(
        number="ZZ-2099-999999",
        institution="Crownfield University",
        holder="Daniel Cole",
        year=2099,
    )
    return verified, flagged


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify a certificate number against format rules, "
                    "a DEMO issuer registry and a DEMO certificate "
                    "registry."
    )
    parser.add_argument("--number",
                        help="Certificate number, e.g. CI-2023-001234")
    parser.add_argument("--institution",
                        help="Issuing institution named on the certificate")
    parser.add_argument("--holder", help="Holder name on the certificate")
    parser.add_argument("--year", help="Year the certificate was issued")
    parser.add_argument("--example", action="store_true",
                        help="Verify the built-in DEMO examples: one "
                             "verified certificate and one flagged one")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the certificate details interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.example:
        verified, flagged = _example()
        if args.json:
            print(json.dumps(
                {
                    "verified_example": _report_json(verified),
                    "flagged_example": _report_json(flagged),
                    "demo": True,
                },
                indent=2,
            ))
        else:
            print("DEMO DATA: every institution and certificate below "
                  "is fictional, for demonstration only.")
            print("\n--- Verified DEMO example ---")
            _print_report(verified)
            print("\n--- Flagged DEMO example ---")
            _print_report(flagged)
        return 0

    if args.interactive or len(sys.argv) == 1:
        report = _interactive()
    else:
        report = verify_certificate(
            number=args.number,
            institution=args.institution,
            holder=args.holder,
            year=args.year,
        )

    if args.json:
        print(json.dumps(_report_json(report), indent=2))
    else:
        _print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
