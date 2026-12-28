# CertVerify

A small tool that checks a certificate's details for the warning signs
of a fake — before an employer hires, enrols or pays on the strength
of it.

## The problem

Employers in Nigeria often verify a candidate's certificate by
phoning the issuing institution and waiting days or weeks for an
answer — or they skip verification entirely and take the certificate
at face value. A forged certificate can look convincing: the right
paper, the right seal, a plausible number. The first line of defence
is the certificate itself: is the number shaped like a real one from
that institution? Does the institution exist? Does the number belong
to the person named on it? Does the year inside the number match the
year claimed, and is that year even possible?

This tool runs those checks and explains each one it finds, with a
trust score and a verdict.

## What it checks

| Check | Why it matters |
| --- | --- |
| Certificate number format | Must match the documented shape `CC-YYYY-SSSSSS` — 2-letter institution code, 4-digit year, 6-digit serial (e.g. `CI-2023-001234`) |
| DEMO issuer registry lookup | Looks the issuing institution up in a small built-in list of fictional institutions; an unknown issuer is a major flag |
| DEMO certificate registry lookup | Looks the number up in a small built-in list of fictional issued certificates |
| Holder match | A number found in the registry with a *different* holder name is a major flag — the number may have been copied onto a fake certificate |
| Year match | The year supplied must match the year on the registry record (or the year inside the number, when the number is not in the registry) |
| Consistency flags | Institution code in the number vs institution named; future year; year before the institution's fictional founding year; year before 1900 |

Scores run 0–100: **VERIFIED** (80–100), **LIKELY GENUINE** (60–79),
**SUSPICIOUS** (30–59), **LIKELY FAKE** (0–29). A low score means
"do not accept this certificate yet — ask the issuing institution to
confirm it". It is not proof the certificate is fake, and a high
score is not proof it is genuine — the data behind the checks is
fictional demo data.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/certverify.git
cd certverify
```

## Run

**Command line — the built-in DEMO examples (one verified, one flagged):**

```bash
python cli.py --example
```

**Command line — your own certificate:**

```bash
python cli.py --number CI-2023-001234 --institution "Central Institute of Technology" --holder "Adaeze Okafor" --year 2023
```

**Command line — number only (institution, holder and year are optional):**

```bash
python cli.py --number CI-2023-001234
```

**Command line — interactive (prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8012
```

## Example

```bash
$ python cli.py --example

DEMO DATA: every institution and certificate below is fictional, for
demonstration only.

--- Verified DEMO example ---

Trust score: 100/100 — VERIFIED
====================================================
Certificate number: CI-2023-001234
DEMO registry match (fictional data):
  Holder: Adaeze Okafor
  Institution: Central Institute of Technology (DEMO)
  Year issued: 2023 | Grade: Distinction
[+15 pts] number_format
         'CI-2023-001234' matches the documented certificate-number
         shape (CC-YYYY-SSSSSS). Format alone does not prove the
         certificate was issued.
[+10 pts] issuer_known
         'Central Institute of Technology (DEMO)' is in the DEMO
         issuer registry (fictional data). Being listed here only
         means the name is one of the four demo institutions.
[ +5 pts] code_matches_institution
         The code in the number (CI) matches the institution named
         (Central Institute of Technology (DEMO)).
[+10 pts] registry_hit
         Certificate CI-2023-001234 is in the DEMO registry: issued
         to Adaeze Okafor by Central Institute of Technology (DEMO)
         in 2023, grade Distinction. This is a fictional demo
         record, not a real institution's record.
[+15 pts] holder_match
         The holder name supplied ('Adaeze Okafor') matches the
         holder on the DEMO registry record.

What to do:
  - Every check that could be run passed against the DEMO data, but
    the data is fictional — confirm the certificate with the issuing
    institution before relying on it.
  - A result here is a DEMO only — this tool has no access to any
    real institution's records. Real verification must come from the
    issuing institution itself: ask it to confirm the certificate
    number, holder and year in writing.
  - Do not hire, enrol or pay on the strength of this result alone.
```

A flagged certificate looks very different:

```bash
$ python cli.py --number ZZ-2099-999999 --institution "Crownfield University" --holder "Daniel Cole" --year 2099

Trust score: 15/100 — LIKELY FAKE
====================================================
Certificate number: ZZ-2099-999999
[+15 pts] number_format
         'ZZ-2099-999999' matches the documented certificate-number
         shape (CC-YYYY-SSSSSS). Format alone does not prove the
         certificate was issued.
[-20 pts] issuer_unknown
         'Crownfield University' is NOT in the DEMO issuer registry.
         That is a major flag: either the institution does not
         exist, its name is misspelt, or it is simply not one of
         the four fictional demo institutions. Check the name with
         the institution itself.
[-10 pts] registry_miss
         Not found in the small DEMO registry. That proves nothing
         on its own — no real institution's records are consulted
         and this demo list holds only six fictional certificates.
         The issuing institution itself must confirm it.
[-20 pts] future_year
         The year in the certificate number (2099) is in the
         future — today is 2026. A certificate cannot have been
         issued in a year that has not happened yet.

What to do:
  - Do NOT accept this certificate. The checks point strongly
    towards a fake or copied certificate.
  - Ask the issuing institution directly whether it issued this
    number, and keep a copy of the certificate if you report it.
```

Note that the flagged number is correctly *shaped* — format alone
never proves a certificate is genuine. All institution names,
holder names, certificate numbers and grades in the examples are
fictional DEMO data. No real university, polytechnic, exam body,
person or organisation is named anywhere in this project.

## The DEMO data

Four fictional institutions (all labelled DEMO):

| Code | Institution | Founded |
| --- | --- | --- |
| CI | Central Institute of Technology (DEMO) | 1998 |
| NI | Northbridge Institute of Business (DEMO) | 2005 |
| RI | Riverbank Institute of Health Sciences (DEMO) | 2010 |
| WI | Westfield College of Computing (DEMO) | 2012 |

Six fictional certificates in the DEMO registry, e.g.
`CI-2023-001234` (Adaeze Okafor, 2023, Distinction),
`NI-2024-002010` (Fatima Bello, 2024, Distinction),
`RI-2021-000045` (Tunde Adeyemi, 2021, Pass),
`WI-2023-003311` (Ngozi Obi, 2023, Merit),
`CI-2022-000587` (Emeka Eze, 2022, Merit),
`NI-2019-000901` (Ibrahim Musa, 2019, Pass).

A certificate number not in this list is reported as "unverified —
not proof of fake": the list holds only six fictional entries, and no
real institution's records are consulted.

## Project structure

```
certverify/
├── checker.py             # checks engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8012)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

45 tests, covering number format (valid/invalid), issuer
known/unknown, registry match, holder mismatch, year mismatch,
scoring bands, and edge cases (empty input, number only, future
year, year before founding, unparseable year).

## What this cannot do

- **It does not query any real institution's records.** There is no
  public API for verifying a certificate against a university,
  polytechnic or exam body's records, so this tool cannot confirm
  that an institution actually issued a certificate. It only checks
  that the number is *shaped* like one from the demo scheme.
- **All issuers and certificates are fictional DEMO data.** The four
  institutions and six certificates were invented for this project so
  the lookup logic can be demonstrated and tested. A certificate not
  being in this list proves nothing — the list holds only six
  fictional entries — and a certificate that *is* in the list is a
  fictional record, not a real one.
- **A "verified" result here is a demo only.** A valid format, a
  known demo issuer and a matching demo record only prove the
  certificate is consistent with the fictional demo data.
  Counterfeiters copy real certificate numbers onto fake
  certificates. Real verification must come from the issuing
  institution itself.
- **It cannot check the physical document.** Only the institution
  that issued it can confirm the paper, seal, signature and security
  features. A certificate that scores well here can still be a
  forgery, and one that scores badly can still be genuine with a
  typo in the details supplied.
- **It names no real institution.** No real university, polytechnic,
  exam body, person or organisation is named anywhere in this
  project, and no real entity is accused of issuing fake
  certificates.

## Notes and limits

- The certificate-number shape validated here (`CC-YYYY-SSSSSS`) is
  a documented shape invented for this demo scheme. Real
  institutions use many different numbering schemes, so a number
  that fails this pattern is "unrecognised format for this scheme",
  not "definitely fake".
- The trust score starts at 50 (neutral — nothing proven either
  way) and each finding moves it up or down: valid format +15,
  known issuer +10, code match +5, registry hit +10, holder match
  +15; invalid format −25, unknown issuer −20, code mismatch −25,
  holder mismatch −50, year mismatch −30, not in registry −10,
  future/implausible year −20, before founding −20. The score is
  capped at 0–100.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
