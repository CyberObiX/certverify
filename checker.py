"""CertVerify — core checks for spotting a fake certificate.

What this tool does:
  1. Validates the *format* of a certificate number against the
     documented shape for the demo scheme.
  2. Looks the issuing institution up in a built-in DEMO registry of
     fictional institutions.
  3. Looks the certificate number up in a built-in DEMO registry of
     fictional issued certificates, and compares the holder name and
     year against the record.
  4. Runs consistency checks: the year inside the number versus the
     year supplied, the institution code inside the number versus the
     institution named, and whether the year is plausible (not in the
     future, not before the institution's fictional founding year).

What it does NOT do: it never contacts any real institution, exam
body or registry — there is no public API for that — and every
issuer and certificate below is fictional DEMO data. A "verified"
result here is a demo only. Real verification must come from the
issuing institution itself.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """One check result (a pass, a warning, or a red flag)."""

    check: str
    points: int
    detail: str


@dataclass
class Institution:
    """One fictional institution in the DEMO issuer registry."""

    code: str  # 2-letter code used in certificate numbers
    name: str  # fictional name (DEMO data)
    founded: int  # fictional founding year (DEMO data)


@dataclass
class Certificate:
    """One fictional issued certificate in the DEMO registry."""

    number: str  # canonical form, e.g. "CI-2023-001234"
    holder: str  # fictional holder name (DEMO data)
    institution_code: str
    year: int
    grade: str


@dataclass
class Report:
    """The full result of verifying one certificate."""

    score: int  # 0-100, higher = more trustworthy
    verdict: str  # VERIFIED / LIKELY GENUINE / SUSPICIOUS / LIKELY FAKE
    number: str  # canonical form of the supplied number ("" if none)
    number_valid: bool | None  # None = not supplied
    issuer_known: bool | None  # None = no institution supplied
    registry_entry: Certificate | None
    findings: list[Finding] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 1. Certificate number format
# ---------------------------------------------------------------------------
# Documented shape for the demo scheme (FORMAT-ONLY check):
#
#     CC-YYYY-SSSSSS
#
#   CC      - 2-letter institution code, e.g. CI, NI, RI, WI
#   YYYY    - 4-digit year the certificate was issued
#   SSSSSS  - 6-digit serial number
#
# Example of a correctly shaped number: "CI-2023-001234".
#
# Hyphens and spaces are optional when typing the number in — the
# number is normalised before checking — but the letters, year and
# serial must be in that order and of those lengths. This pattern
# only checks the SHAPE of the string. A number that matches can
# still be fake, copied from a real certificate, or invented.
# Confirm a certificate with the issuing institution itself — never
# from the number alone.
NUMBER_PATTERN = re.compile(r"^[A-Z]{2}\d{4}\d{6}$")

NUMBER_FORMAT_HELP = (
    "Expected shape: CC-YYYY-SSSSSS — 2-letter institution code, "
    "4-digit year, 6-digit serial (e.g. CI-2023-001234). This is a "
    "format-only check; it does not confirm the certificate exists "
    "or is genuine."
)


def normalise_number(value: str | None) -> str:
    """Upper-case and strip hyphens, spaces and surrounding whitespace."""
    return re.sub(r"[\s-]+", "", str(value or "").strip().upper())


def canonical_number(value: str | None) -> str:
    """Return the number in canonical CC-YYYY-SSSSSS form, or "".

    Numbers that do not match the documented shape are returned
    upper-cased and stripped, but not reformatted.
    """
    cleaned = normalise_number(value)
    if NUMBER_PATTERN.match(cleaned):
        return f"{cleaned[:2]}-{cleaned[2:6]}-{cleaned[6:]}"
    return cleaned


def validate_number(value: str | None) -> tuple[bool, str]:
    """Check a certificate number against the documented format.

    Returns (is_valid, detail). A blank number is invalid with a
    note saying none was supplied. This is format-only: a match says
    nothing about whether the certificate is real.
    """
    cleaned = normalise_number(value)
    if not cleaned:
        return False, "No certificate number was supplied."
    if NUMBER_PATTERN.match(cleaned):
        return True, (
            f"'{canonical_number(value)}' matches the documented "
            "certificate-number shape (CC-YYYY-SSSSSS). Format alone "
            "does not prove the certificate was issued."
        )
    return False, (
        f"'{cleaned}' does not match the documented shape. "
        + NUMBER_FORMAT_HELP
    )


def number_parts(value: str | None) -> tuple[str, int | None, str] | None:
    """Split a valid-shaped number into (code, year, serial).

    Returns None when the number does not match the documented shape.
    """
    cleaned = normalise_number(value)
    if not NUMBER_PATTERN.match(cleaned):
        return None
    return cleaned[:2], int(cleaned[2:6]), cleaned[6:]


# ---------------------------------------------------------------------------
# 2. DEMO issuer registry (fictional institutions)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional institutions for demonstration only. ***
# These institutions do not exist. Their names, codes and founding
# years were invented so the issuer lookup and consistency logic can
# be demonstrated and tested without naming any real university,
# polytechnic or exam body.

DEMO_INSTITUTIONS: list[Institution] = [
    Institution(
        code="CI",
        name="Central Institute of Technology (DEMO)",
        founded=1998,
    ),
    Institution(
        code="NI",
        name="Northbridge Institute of Business (DEMO)",
        founded=2005,
    ),
    Institution(
        code="RI",
        name="Riverbank Institute of Health Sciences (DEMO)",
        founded=2010,
    ),
    Institution(
        code="WI",
        name="Westfield College of Computing (DEMO)",
        founded=2012,
    ),
]

INSTITUTIONS_BY_CODE = {inst.code: inst for inst in DEMO_INSTITUTIONS}
INSTITUTIONS_BY_NAME = {
    inst.name.lower(): inst for inst in DEMO_INSTITUTIONS
}


def lookup_institution(name: str | None) -> Institution | None:
    """Find a DEMO institution by name (case-insensitive).

    Matches the full name with or without the " (DEMO)" suffix, so a
    user can type the plain name. Returns None for an unknown name.
    """
    if not name or not str(name).strip():
        return None
    cleaned = str(name).strip().lower()
    if cleaned in INSTITUTIONS_BY_NAME:
        return INSTITUTIONS_BY_NAME[cleaned]
    for inst in DEMO_INSTITUTIONS:
        plain = inst.name.lower().replace(" (demo)", "")
        if cleaned == plain:
            return inst
    return None


# ---------------------------------------------------------------------------
# 3. DEMO certificate registry (fictional issued certificates)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional certificates for demonstration only. ***
# These certificates, holders and grades do not exist. They were
# invented so the registry lookup, holder-match and year-match logic
# can be demonstrated and tested without claiming access to any real
# institution's records.

DEMO_CERTIFICATES: list[Certificate] = [
    Certificate(
        number="CI-2023-001234",
        holder="Adaeze Okafor",
        institution_code="CI",
        year=2023,
        grade="Distinction",
    ),
    Certificate(
        number="CI-2022-000587",
        holder="Emeka Eze",
        institution_code="CI",
        year=2022,
        grade="Merit",
    ),
    Certificate(
        number="NI-2024-002010",
        holder="Fatima Bello",
        institution_code="NI",
        year=2024,
        grade="Distinction",
    ),
    Certificate(
        number="RI-2021-000045",
        holder="Tunde Adeyemi",
        institution_code="RI",
        year=2021,
        grade="Pass",
    ),
    Certificate(
        number="WI-2023-003311",
        holder="Ngozi Obi",
        institution_code="WI",
        year=2023,
        grade="Merit",
    ),
    Certificate(
        number="NI-2019-000901",
        holder="Ibrahim Musa",
        institution_code="NI",
        year=2019,
        grade="Pass",
    ),
]

CERTIFICATES_BY_NUMBER = {
    normalise_number(cert.number): cert for cert in DEMO_CERTIFICATES
}


def lookup_certificate(number: str | None) -> Certificate | None:
    """Find a DEMO certificate by number, or None.

    A miss means "not in this small DEMO registry" — it is not
    evidence the certificate is fake, because no real institution's
    records are consulted and this demo list holds only six
    fictional certificates.
    """
    cleaned = normalise_number(number)
    if not cleaned:
        return None
    return CERTIFICATES_BY_NUMBER.get(cleaned)


def _same_holder(supplied: str | None, recorded: str) -> bool:
    """Compare holder names case-insensitively, ignoring extra spaces."""
    if not supplied:
        return False
    clean = lambda s: re.sub(r"\s+", " ", str(s).strip().lower())
    return clean(supplied) == clean(recorded)


def _parse_year(value: str | int | None) -> int | None:
    """Parse a supplied year to an int, or None if blank/unparseable."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if not re.fullmatch(r"\d{4}", text):
        return None
    return int(text)


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------
# The trust score starts at 50 (neutral — nothing proven either way)
# and each finding moves it up or down. It is capped at 0-100.
BASE_SCORE = 50

FORMAT_VALID_POINTS = 15
FORMAT_INVALID_POINTS = -25
NO_NUMBER_POINTS = -50
ISSUER_KNOWN_POINTS = 10
ISSUER_UNKNOWN_POINTS = -20
CODE_MATCH_POINTS = 5
CODE_MISMATCH_POINTS = -25
REGISTRY_HIT_POINTS = 10
HOLDER_MATCH_POINTS = 15
HOLDER_MISMATCH_POINTS = -50
YEAR_MISMATCH_POINTS = -30
REGISTRY_MISS_POINTS = -10
FUTURE_YEAR_POINTS = -20
BEFORE_FOUNDING_POINTS = -20
IMPLAUSIBLE_YEAR_POINTS = -20


def verify_certificate(
    number: str | None = None,
    institution: str | None = None,
    holder: str | None = None,
    year: str | int | None = None,
) -> Report:
    """Verify one certificate and return a scored Report.

    Only the certificate number is required. Institution, holder and
    year are optional, but every detail supplied is checked against
    the number and the DEMO registries. A result of VERIFIED here is
    a demo only — real verification must come from the issuing
    institution itself.
    """
    findings: list[Finding] = []
    score = BASE_SCORE

    def add(check: str, points: int, detail: str) -> None:
        nonlocal score
        score += points
        findings.append(Finding(check, points, detail))

    supplied_year = _parse_year(year)
    if year is not None and str(year).strip() and supplied_year is None:
        findings.append(Finding(
            "year_unparseable", 0,
            f"The year supplied ('{str(year).strip()}') is not a "
            "4-digit year, so it was ignored."))

    # --- 1. Certificate number format -------------------------------
    number_valid: bool | None = None
    parts = None
    if number and str(number).strip():
        number_valid, detail = validate_number(number)
        parts = number_parts(number)
        if number_valid:
            add("number_format", FORMAT_VALID_POINTS, detail)
        else:
            add("number_format", FORMAT_INVALID_POINTS, detail)
    else:
        add("no_number", NO_NUMBER_POINTS,
            "No certificate number was supplied, so nothing can be "
            "verified. A certificate with no number cannot be checked "
            "at all — ask the issuing institution for the number.")

    # --- 2. Issuer registry lookup -----------------------------------
    issuer_known: bool | None = None
    named_institution = lookup_institution(institution)
    if institution and str(institution).strip():
        issuer_known = named_institution is not None
        if named_institution is not None:
            add("issuer_known", ISSUER_KNOWN_POINTS,
                f"'{named_institution.name}' is in the DEMO issuer "
                "registry (fictional data). Being listed here only "
                "means the name is one of the four demo institutions.")
        else:
            add("issuer_unknown", ISSUER_UNKNOWN_POINTS,
                f"'{str(institution).strip()}' is NOT in the DEMO "
                "issuer registry. That is a major flag: either the "
                "institution does not exist, its name is misspelt, or "
                "it is simply not one of the four fictional demo "
                "institutions. Check the name with the institution "
                "itself.")
    else:
        findings.append(Finding(
            "issuer_not_supplied", 0,
            "No issuing institution was supplied, so the issuer could "
            "not be checked against the DEMO registry."))

    # --- 3. Institution code vs institution named --------------------
    if parts is not None and named_institution is not None:
        code = parts[0]
        if code == named_institution.code:
            add("code_matches_institution", CODE_MATCH_POINTS,
                f"The code in the number ({code}) matches the "
                f"institution named ({named_institution.name}).")
        else:
            code_institution = INSTITUTIONS_BY_CODE.get(code)
            if code_institution is not None:
                add("code_mismatch", CODE_MISMATCH_POINTS,
                    f"The code in the number ({code}) belongs to "
                    f"{code_institution.name}, but the institution "
                    f"named is {named_institution.name}. A number "
                    "whose code points to a different institution "
                    "than the one named is a strong warning sign.")
            else:
                add("code_mismatch", CODE_MISMATCH_POINTS,
                    f"The code in the number ({code}) does not match "
                    f"the institution named "
                    f"({named_institution.name}), and the code itself "
                    "is not a code in the DEMO issuer registry.")
    elif parts is not None and institution and str(institution).strip():
        # Institution named but unknown: the code cannot be matched
        # to it, and the unknown-issuer flag above already covers it.
        findings.append(Finding(
            "code_unchecked", 0,
            "The institution named is not in the DEMO issuer registry, "
            "so the code in the number could not be matched to it."))

    # --- 4. Certificate registry lookup ------------------------------
    entry = lookup_certificate(number) if number else None
    if entry is not None:
        add("registry_hit", REGISTRY_HIT_POINTS,
            f"Certificate {entry.number} is in the DEMO registry: "
            f"issued to {entry.holder} by "
            f"{INSTITUTIONS_BY_CODE[entry.institution_code].name} "
            f"in {entry.year}, grade {entry.grade}. This is a "
            "fictional demo record, not a real institution's record.")
        if holder and str(holder).strip():
            if _same_holder(holder, entry.holder):
                add("holder_match", HOLDER_MATCH_POINTS,
                    f"The holder name supplied ('{str(holder).strip()}') "
                    "matches the holder on the DEMO registry record.")
            else:
                add("holder_mismatch", HOLDER_MISMATCH_POINTS,
                    f"The holder name supplied "
                    f"('{str(holder).strip()}') does NOT match the "
                    f"holder on the DEMO registry record "
                    f"('{entry.holder}'). A certificate number that "
                    "belongs to somebody else is a major flag — the "
                    "number may have been copied onto a fake "
                    "certificate.")
        else:
            findings.append(Finding(
                "holder_not_supplied", 0,
                "No holder name was supplied, so the name on the "
                "certificate could not be compared with the DEMO "
                "registry record."))
        if supplied_year is not None and supplied_year != entry.year:
            add("year_mismatch", YEAR_MISMATCH_POINTS,
                f"The year supplied ({supplied_year}) does not match "
                f"the year on the DEMO registry record ({entry.year}).")
    elif number and str(number).strip():
        add("registry_miss", REGISTRY_MISS_POINTS,
            "Not found in the small DEMO registry. That proves nothing "
            "on its own — no real institution's records are consulted "
            "and this demo list holds only six fictional certificates. "
            "The issuing institution itself must confirm it.")
        # Year consistency: year inside the number vs year supplied.
        if parts is not None and supplied_year is not None:
            if supplied_year != parts[1]:
                add("year_mismatch", YEAR_MISMATCH_POINTS,
                    f"The year supplied ({supplied_year}) does not "
                    f"match the year inside the certificate number "
                    f"({parts[1]}). One of them is wrong.")
            else:
                findings.append(Finding(
                    "year_consistent", 0,
                    f"The year supplied ({supplied_year}) matches the "
                    "year inside the certificate number."))

    # --- 5. Year plausibility ----------------------------------------
    years_to_check = []
    if parts is not None:
        years_to_check.append(("in the certificate number", parts[1]))
    if supplied_year is not None:
        years_to_check.append(("supplied", supplied_year))
    if entry is not None:
        years_to_check.append(("on the DEMO registry record", entry.year))
    today = date.today().year
    checked_future = False
    checked_implausible = False
    for label, yr in years_to_check:
        if yr > today and not checked_future:
            checked_future = True
            add("future_year", FUTURE_YEAR_POINTS,
                f"The year {label} ({yr}) is in the future — today is "
                f"{today}. A certificate cannot have been issued in a "
                "year that has not happened yet.")
        if yr < 1900 and not checked_implausible:
            checked_implausible = True
            add("implausible_year", IMPLAUSIBLE_YEAR_POINTS,
                f"The year {label} ({yr}) is before 1900. No "
                "certificate in this scheme could have been issued "
                "then.")
    # Before the institution's fictional founding year.
    founding = None
    if named_institution is not None:
        founding = named_institution
    elif parts is not None:
        founding = INSTITUTIONS_BY_CODE.get(parts[0])
    elif entry is not None:
        founding = INSTITUTIONS_BY_CODE.get(entry.institution_code)
    if founding is not None:
        for label, yr in years_to_check:
            if yr < founding.founded:
                add("before_founding", BEFORE_FOUNDING_POINTS,
                    f"The year {label} ({yr}) is before "
                    f"{founding.name} was founded "
                    f"({founding.founded}, fictional DEMO data). A "
                    "certificate cannot predate its issuer.")
                break

    score = max(0, min(100, score))
    verdict = _verdict(score)
    return Report(
        score=score,
        verdict=verdict,
        number=canonical_number(number),
        number_valid=number_valid,
        issuer_known=issuer_known,
        registry_entry=entry,
        findings=findings,
        advice=_advice(verdict, entry is not None),
    )


def _verdict(score: int) -> str:
    if score >= 80:
        return "VERIFIED"
    if score >= 60:
        return "LIKELY GENUINE"
    if score >= 30:
        return "SUSPICIOUS"
    return "LIKELY FAKE"


def _advice(verdict: str, registry_hit: bool) -> list[str]:
    base = [
        "A result here is a DEMO only — this tool has no access to "
        "any real institution's records. Real verification must come "
        "from the issuing institution itself: ask it to confirm the "
        "certificate number, holder and year in writing.",
        "Do not hire, enrol or pay on the strength of this result "
        "alone.",
    ]
    if verdict == "VERIFIED":
        return [
            "Every check that could be run passed against the DEMO "
            "data, but the data is fictional — confirm the certificate "
            "with the issuing institution before relying on it.",
        ] + base
    if verdict == "LIKELY GENUINE":
        return [
            "The checks lean genuine, but something could not be "
            "confirmed. Ask the issuing institution to confirm the "
            "certificate before relying on it.",
        ] + base
    if verdict == "SUSPICIOUS":
        return [
            "Do not accept this certificate yet. Ask the holder for "
            "the original document and ask the issuing institution to "
            "confirm the number, holder and year.",
            "Check the spelling of the institution and holder names — "
            "a typo can look like a mismatch.",
        ] + base
    return [
        "Do NOT accept this certificate. The checks point strongly "
        "towards a fake or copied certificate.",
        "Ask the issuing institution directly whether it issued this "
        "number, and keep a copy of the certificate if you report it.",
    ] + base
