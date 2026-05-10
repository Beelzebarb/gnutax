"""Auto-fill CRA fillable PDF forms with engine-computed values.

CRA's fillable T1/T2/schedule PDFs use AcroForm fields named
`Line_NNNNN_Amount[0]` where NNNNN is the T1 line number. We regex-match
those, look up the engine value, and write back via pypdf.

Usage:
    from gnutax.core.pdf_fill import fill_form
    out = fill_form(
        src_pdf="cache/forms/2025/5000-r/5000-r-fill-25e.pdf",
        dest_pdf="filled-returns/john-doe-2025-T1.pdf",
        doc=return_doc,
        form_code="T1",
    )
    # → out.field_count, out.filled_count, out.dest_path

Identification fields (name, address, SIN, DOB) are filled from
ReturnState.filing keys: first_name, last_name, sin, address1, city, prov,
postal_code, dob (YYYY-MM-DD).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pypdf

# Regex for CRA's standard line fields: "Line_10100_Amount[0]"
LINE_FIELD_RE = re.compile(r"Line_(\d+)_Amount", re.IGNORECASE)

# Identification field synonyms — multiple CRA forms use slightly different
# field names for the same human concept. Lookup is best-effort.
ID_FIELD_MAP = {
    "first_name":   ["ID_FirstNameInitial", "FirstName", "First_Name"],
    "last_name":    ["ID_LastName", "LastName", "Last_Name"],
    "address1":     ["ID_MailingAddress", "Address", "Mailing_Address"],
    "city":         ["ID_City", "City"],
    "postal_code":  ["PostalCode", "Postal_Code"],
    "email":        ["EmailAddress", "Email"],
    "sin":          ["SIN", "Social_Insurance"],
    "dob":          ["DateBirth_Comb", "DateOfBirth", "Date_of_Birth"],
    "spouse_first_name": ["Spouse_First_Name", "Spouse_FirstName"],
}


@dataclass
class FillResult:
    dest_path: Path
    field_count: int           # total form fields in the PDF
    line_field_count: int      # how many Line_NNNNN fields were detected
    filled_count: int          # how many we successfully populated
    skipped_no_value: int      # had a Line_ field but engine returned 0
    unmapped: list[str]        # field names we didn't recognize
    warnings: list[str]


def fill_form(src_pdf: str | Path,
              dest_pdf: str | Path,
              doc,                       # ReturnDoc — duck-typed
              form_code: str = "T1") -> FillResult:
    """Fill a CRA fillable PDF with values from a ReturnDoc.

    Returns FillResult with statistics.
    """
    src = Path(src_pdf)
    dest = Path(dest_pdf)
    dest.parent.mkdir(parents=True, exist_ok=True)

    reader = pypdf.PdfReader(str(src))
    writer = pypdf.PdfWriter()
    writer.append_pages_from_reader(reader)

    # Collect all field names across all pages
    fields_dict = reader.get_form_text_fields() or {}
    field_names = list(fields_dict.keys())

    line_fields: list[tuple[str, str]] = []   # (field_name, line_num)
    unmapped: list[str] = []
    for fname in field_names:
        m = LINE_FIELD_RE.search(fname)
        if m:
            line_fields.append((fname, m.group(1)))
        else:
            unmapped.append(fname)

    # Build the values dict
    values: dict[str, str] = {}
    skipped = 0
    warnings: list[str] = []

    # Identification fields from ReturnState.filing
    filing = (getattr(doc.state, "filing", {}) or {})
    for key, candidates in ID_FIELD_MAP.items():
        v = filing.get(key)
        if v is None or v == "":
            continue
        for cand in candidates:
            for fname in field_names:
                if cand.lower() in fname.lower():
                    values[fname] = str(v)
                    break

    # Line fields — pull from engine
    for fname, line_num in line_fields:
        try:
            val = doc.line(form_code, line_num)
        except Exception as e:
            warnings.append(f"engine error on {form_code}.{line_num}: {e}")
            continue
        if val is None or val == 0:
            skipped += 1
            continue
        # CRA forms expect amounts WITHOUT the dollar sign, comma-separated to 2dp.
        values[fname] = f"{val:,.2f}"

    # Apply: pypdf API — update_page_form_field_values per page
    for page in writer.pages:
        try:
            writer.update_page_form_field_values(page, values)
        except Exception as e:
            warnings.append(f"page-level fill failed: {e}")

    # Some forms need NeedAppearances=true so viewers regenerate the field
    # appearances after fill. Set on the AcroForm dictionary if present.
    try:
        catalog = writer._root_object  # type: ignore
        if "/AcroForm" in catalog:
            catalog["/AcroForm"].update(
                {pypdf.generic.NameObject("/NeedAppearances"): pypdf.generic.BooleanObject(True)}
            )
    except Exception as e:
        warnings.append(f"could not set NeedAppearances: {e}")

    with open(dest, "wb") as fh:
        writer.write(fh)

    return FillResult(
        dest_path=dest,
        field_count=len(field_names),
        line_field_count=len(line_fields),
        filled_count=len(values),
        skipped_no_value=skipped,
        unmapped=unmapped,
        warnings=warnings,
    )


# ---------- bulk fill: every CRA form in a return ----------

# Map from cached-form-code → (engine form code, output filename stem)
FORM_TO_ENGINE = {
    "5000-r":   ("T1",          "T1-General"),
    "5000-s1":  ("SCHEDULE_1",  "Sch1-Federal-Tax"),
    "5000-s3":  ("SCHEDULE_3",  "Sch3-Capital-Gains"),
    "5000-s5":  ("SCHEDULE_5",  "Sch5-Spouse-Dependants"),
    "5000-s7":  ("SCHEDULE_7",  "Sch7-RRSP"),
    "5000-s8":  ("SCHEDULE_8",  "Sch8-CPP-QPP"),
    "5000-s9":  ("SCHEDULE_9",  "Sch9-Donations"),
    "5000-s11": ("SCHEDULE_11", "Sch11-Tuition"),
    "on428":    ("FORM_428_ON", "ON428-Provincial-Tax"),
    "on479":    ("FORM_479_ON", "ON479-Refundable-Credits"),
    "bc428":    ("FORM_428_BC", "BC428-Provincial-Tax"),
    "ab428":    ("FORM_428_AB", "AB428-Provincial-Tax"),
    "mb428":    ("FORM_428_MB", "MB428-Provincial-Tax"),
    "sk428":    ("FORM_428_SK", "SK428-Provincial-Tax"),
    "ns428":    ("FORM_428_NS", "NS428-Provincial-Tax"),
    "nb428":    ("FORM_428_NB", "NB428-Provincial-Tax"),
    "nl428":    ("FORM_428_NL", "NL428-Provincial-Tax"),
    "pe428":    ("FORM_428_PE", "PE428-Provincial-Tax"),
    "yt428":    ("FORM_428_YT", "YT428-Territorial-Tax"),
    "nt428":    ("FORM_428_NT", "NT428-Territorial-Tax"),
    "nu428":    ("FORM_428_NU", "NU428-Territorial-Tax"),
    "t2125":    ("T2125",       "T2125-Self-Employment"),
    "t776":     ("T776",        "T776-Rental"),
}


def bulk_fill_for_return(doc,
                          source_dir: Path,
                          output_dir: Path,
                          year: Optional[int] = None) -> list[FillResult]:
    """Fill every cached CRA form for which we have an engine-side counterpart.

    source_dir: where downloaded PDFs live (e.g. forms_cache_dir() / str(year)).
    output_dir: where filled PDFs land. Created if missing.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[FillResult] = []
    yr = year or doc.state.year

    for form_code, (engine_code, stem) in FORM_TO_ENGINE.items():
        form_dir = source_dir / form_code
        if not form_dir.exists():
            continue
        pdfs = list(form_dir.glob("*-fill-*.pdf")) or list(form_dir.glob("*.pdf"))
        if not pdfs:
            continue
        src = pdfs[0]
        dest = output_dir / f"{stem}-{yr}.pdf"
        try:
            results.append(fill_form(src, dest, doc, engine_code))
        except Exception as e:
            results.append(FillResult(
                dest_path=dest, field_count=0, line_field_count=0,
                filled_count=0, skipped_no_value=0, unmapped=[],
                warnings=[f"fill_form crashed: {type(e).__name__}: {e}"],
            ))
    return results
