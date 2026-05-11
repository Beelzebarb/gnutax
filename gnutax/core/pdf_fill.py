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

import io

import pypdf

# pikepdf used as a decrypt pre-processor. CRA's fillable PDFs are
# AES-encrypted with an empty password, which trips up pypdf 6.x on the
# clone path. pikepdf wraps qpdf (the C++ PDF toolkit) and handles every
# encryption variant cleanly. We open with pikepdf, save unencrypted to
# a BytesIO buffer, then let pypdf do its existing form-fill work.
try:
    import pikepdf
    HAVE_PIKEPDF = True
except ImportError:
    HAVE_PIKEPDF = False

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

    # CRA's fillable PDFs are AES-encrypted with an empty password. pypdf
    # 6.x crashes on the clone path with these (AES block-length mismatch
    # bug). pikepdf (qpdf-based) decrypts them cleanly. We use pikepdf as
    # a pre-processor: open + save unencrypted to a buffer, then hand the
    # decrypted bytes to pypdf for the actual form-fill work.
    buffer: io.BytesIO | None = None
    if HAVE_PIKEPDF:
        try:
            with pikepdf.open(str(src), allow_overwriting_input=False) as p:
                buffer = io.BytesIO()
                p.save(buffer)
                buffer.seek(0)
        except Exception as e:
            return FillResult(
                dest_path=dest, field_count=0, line_field_count=0,
                filled_count=0, skipped_no_value=0, unmapped=[],
                warnings=[f"pikepdf pre-process failed: {type(e).__name__}: {e}"],
            )
    else:
        return FillResult(
            dest_path=dest, field_count=0, line_field_count=0,
            filled_count=0, skipped_no_value=0, unmapped=[],
            warnings=[
                "pikepdf not installed — CRA PDFs are AES-encrypted and pypdf "
                "alone can't decrypt them. Run: pip install pikepdf"
            ],
        )

    # Now pypdf works cleanly on the decrypted buffer.
    reader = pypdf.PdfReader(buffer, strict=False)
    writer = pypdf.PdfWriter(clone_from=reader)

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

# Province → 4-digit CRA T1-package code (e.g. ON=5006). Mirrors the
# PROVINCE_CODE dict in form_loader.py. Each province ships:
#   {code}-r   → T1 General (province-specific)
#   {code}-c   → Form 428 (provincial tax)
#   {code}-tc  → Provincial credits worksheet
PROVINCE_CRA_CODE = {
    "NL": "5001", "PE": "5002", "NS": "5003", "NB": "5004",
    "QC": "5005", "ON": "5006", "MB": "5007", "SK": "5008",
    "AB": "5009", "BC": "5010", "YT": "5011", "NT": "5012",
    "NU": "5013",
}

# =====================================================================
# PERSONAL T1 — federal forms (province-agnostic)
# =====================================================================
PERSONAL_FEDERAL_FORMS = {
    "5000-r":   ("T1",          "T1-General"),                 # generic T1 fallback
    # NOTE: Schedule 1 (federal tax) and Schedule 4 (investment income) were
    # merged into T1 itself by CRA — no separate engine forms exist.
    "5000-s2":  ("SCHEDULE_2",  "Sch2-Spouse-Transfer"),
    "5000-s3":  ("SCHEDULE_3",  "Sch3-Capital-Gains"),
    "5000-s5":  ("SCHEDULE_5",  "Sch5-Spouse-Dependants"),
    "5000-s6":  ("SCHEDULE_6",  "Sch6-Canada-Workers-Benefit"),
    "5000-s7":  ("SCHEDULE_7",  "Sch7-RRSP"),
    "5000-s8":  ("SCHEDULE_8",  "Sch8-CPP-QPP"),
    "5000-s9":  ("SCHEDULE_9",  "Sch9-Donations"),
    "5000-s11": ("SCHEDULE_11", "Sch11-Tuition"),
    "5000-s12": ("SCHEDULE_12", "Sch12-MHRTC"),
    "5000-s13": ("SCHEDULE_13", "Sch13-EI-Self-Employed"),
    "5000-d1":  ("T1",          "T1-Worksheet"),               # federal worksheet feeds T1
    # Income statements
    "t2125":    ("T2125",       "T2125-Self-Employment"),
    "t2042":    ("T2042",       "T2042-Farming"),
    "t2121":    ("T2121",       "T2121-Fishing"),
    "t776":     ("T776",        "T776-Rental"),
    "t777":     ("T777",        "T777-Employment-Expenses"),
    # Specific situations
    "t1135":    ("T1135",       "T1135-Foreign-Income"),
    "t1-m":     ("T1-M",        "T1M-Moving-Expenses"),
    "t1a":      ("T1A",         "T1A-Loss-Carryback"),
    "t929":     ("T929",        "T929-Disability-Supports"),
    "t2222":    ("T2222",       "T2222-Northern-Residents"),
    "t778":     ("T778",        "T778-Child-Care"),
    "t657":     ("T657",        "T657-Capital-Gains-Exemption"),
    "t691":     ("T691",        "T691-AMT"),
    "t1206":    ("T1206",       "T1206-TOSI"),
    "t1223":    ("T1223",       "T1223-Clergy-Residence"),
    "t1229":    ("T1229",       "T1229-Resource-Depletion"),
    "t2209":    ("T2209",       "T2209-Foreign-Tax-Credit"),
    "t1032":    ("T1032",       "T1032-Pension-Split"),
    "t90":      ("T90",         "T90-Indian-Act-Exempt"),
    "rc381":    ("RC381",       "RC381-CPP-Inter-Provincial"),
    "gst370":   ("GST370",      "GST370-Employee-GSTHST-Rebate"),
    "t2038-ind":("T2038-IND",   "T2038IND-Investment-Tax-Credit"),
    "5006-a":   ("FORM_428_ON", "ON-BEN"),                     # ON-only application
}


def _province_personal_forms(province: str) -> dict[str, tuple[str, str]]:
    """Province-specific T1 + Form 428 + worksheet."""
    code = PROVINCE_CRA_CODE.get(province)
    if not code:
        return {}
    return {
        f"{code}-r":  ("T1",                    f"T1-General-{province}"),
        f"{code}-c":  (f"FORM_428_{province}",  f"{province}428-Provincial-Tax"),
        f"{code}-tc": (f"FORM_428_{province}",  f"{province}428-Worksheet"),
    }


# =====================================================================
# CORPORATE T2 — main return + every schedule + provincial T2 + special elections
# =====================================================================
CORP_FEDERAL_FORMS = {
    # Main return
    "t2":         ("T2",                  "T2-Corporation-Income-Tax-Return"),
    "t2-fill":    ("T2",                  "T2-Corporation-Income-Tax-Return"),
    # T2 Schedules — every CRA-published one we have engine data for
    "t2sch1":     ("T2_SCHEDULE_1",       "T2Sch1-Net-Income-Reconciliation"),
    "t2sch2":     ("T2_SCHEDULE_2",       "T2Sch2-Charitable-Donations-Carryforward"),
    "t2sch3":     ("T2_SCHEDULE_3",       "T2Sch3-Dividends-Received"),
    "t2sch4":     ("T2_SCHEDULE_4",       "T2Sch4-Continuity-of-Losses"),
    "t2sch5":     ("T2_SCHEDULE_5",       "T2Sch5-Provincial-Allocation"),
    "t2sch6":     ("T2_SCHEDULE_6",       "T2Sch6-Capital-Gains-Losses"),
    "t2sch7":     ("T2_SCHEDULE_7",       "T2Sch7-Aggregate-Investment-Income"),
    "t2sch8":     ("T2_SCHEDULE_8",       "T2Sch8-CCA"),
    "t2sch9":     ("T2_SCHEDULE_9",       "T2Sch9-Related-Associated-Corps"),
    "t2sch11":    ("T2_SCHEDULE_11",      "T2Sch11-Shareholder-Transactions"),
    "t2sch12":    ("T2_SCHEDULE_12",      "T2Sch12"),
    "t2sch13":    ("T2_SCHEDULE_13",      "T2Sch13"),
    "t2sch14":    ("T2_SCHEDULE_14",      "T2Sch14"),
    "t2sch17":    ("T2_SCHEDULE_17",      "T2Sch17"),
    "t2sch19":    ("T2_SCHEDULE_19",      "T2Sch19-Foreign-Affiliate"),
    "t2sch21":    ("T2_SCHEDULE_21",      "T2Sch21-Foreign-Tax-Credits"),
    "t2sch23":    ("T2_SCHEDULE_23",      "T2Sch23"),
    "t2sch25":    ("T2_SCHEDULE_25",      "T2Sch25"),
    "t2sch27":    ("T2_SCHEDULE_27",      "T2Sch27"),
    "t2sch28":    ("T2_SCHEDULE_28",      "T2Sch28"),
    "t2sch31":    ("T2_SCHEDULE_31",      "T2Sch31-Investment-Tax-Credit"),
    "t2sch32":    ("T2_SCHEDULE_32",      "T2Sch32-SR-and-ED"),
    "t2sch33":    ("T2_SCHEDULE_33",      "T2Sch33-Taxable-Capital"),
    "t2sch35":    ("T2_SCHEDULE_35",      "T2Sch35-Financial-Institution-Capital"),
    "t2sch38":    ("T2_SCHEDULE_38",      "T2Sch38-Part-VI-Capital-Tax"),
    "t2sch42":    ("T2_SCHEDULE_42",      "T2Sch42-Unused-Part-I-TC"),
    "t2sch43":    ("T2_SCHEDULE_43",      "T2Sch43-Thin-Capitalization"),
    "t2sch50":    ("T2_SCHEDULE_50",      "T2Sch50-Shareholder-Info"),
    "t2sch53":    ("T2_SCHEDULE_53",      "T2Sch53-GRIP"),
    "t2sch54":    ("T2_SCHEDULE_54",      "T2Sch54-LRIP"),
    "t2sch55":    ("T2_SCHEDULE_55",      "T2Sch55-Part-III1-Tax"),
    "t2sch71":    ("T2_SCHEDULE_71",      "T2Sch71-Non-CCPC-Investment-Income"),
    "t2sch73":    ("T2_SCHEDULE_73",      "T2Sch73-Life-Insurance-Corps"),
    "t2sch74":    ("T2_SCHEDULE_74",      "T2Sch74-Foreign-Branch-Income"),
    "t2sch88":    ("T2_SCHEDULE_88",      "T2Sch88-Internet-Business"),
    "t2sch89":    ("T2_SCHEDULE_89",      "T2Sch89-RDTOH"),
    "t2sch91":    ("T2_SCHEDULE_91",      "T2Sch91-Designated-Investments"),
    "t2sch100":   ("T2_SCHEDULE_100",     "T2Sch100-GIFI-Balance-Sheet"),
    "t2sch125":   ("T2_SCHEDULE_125",     "T2Sch125-GIFI-Income-Statement"),
    "t2sch130":   ("T2_SCHEDULE_130",     "T2Sch130"),
    "t2sch141":   ("T2_SCHEDULE_141",     "T2Sch141"),
    # Specialty corporate elections
    "t2054":      ("T2054",               "T2054-Capital-Dividend-Election"),
}


def _province_corp_forms(province: str) -> dict[str, tuple[str, str]]:
    """Province-specific T2 / corporate forms.

    Each province has a corporate-tax form. CRA hosts all of them with codes
    like 't2-{province-name}'. We use the engine codes FORM_T2_CORP_<PROV>.

    Quebec corporate goes through CO-17 (Revenu Québec, separate).
    Alberta corporate goes through AT1 (Tax & Revenue Administration).
    """
    code = province.upper()
    out = {
        # Generic naming patterns CRA / provinces use
        f"t2-{code.lower()}": (f"FORM_T2_CORP_{code}", f"T2-{code}-Provincial"),
    }
    if code == "QC":
        out.update({
            "co-17":           ("CO17",            "CO17-Quebec-Corporate"),
            "co-17-annexe-b":  ("CO17_ANNEXE_B",   "CO17-Annexe-B-Associated-Corps"),
            "co-17-annexe-c":  ("CO17_ANNEXE_C",   "CO17-Annexe-C-CCA"),
            "co-17-annexe-e":  ("CO17_ANNEXE_E",   "CO17-Annexe-E-QC-Allocation"),
            "co-17-annexe-t":  ("CO17_ANNEXE_T",   "CO17-Annexe-T-New-Corp-Holiday"),
            "co-771":          ("CO_771",          "CO771-QC-SBD"),
            "co-1029-7":       ("CO_1029_7",       "CO10297-QC-RD-Wage-TC"),
            "co-1029-8-36-sm": ("CO_1029_8_36_SM", "CO10298-SR-and-ED-QC"),
            "co-737-si":       ("CO_737_SI",       "CO737SI-Foreign-Researcher-Holiday"),
        })
    if code == "AB":
        out.update({
            "at1":             ("AT1",             "AT1-Alberta-Corporate"),
            "at1-sch1":        ("AT1_SCHEDULE_1",  "AT1Sch1-AB-SBD"),
            "at1-sch2":        ("AT1_SCHEDULE_2",  "AT1Sch2-AB-Allocation"),
            "at1-sch3":        ("AT1_SCHEDULE_3",  "AT1Sch3-AB-CCA"),
            "at1-sch5":        ("AT1_SCHEDULE_5",  "AT1Sch5-Royalty-TC"),
            "at1-sch13":       ("AT1_SCHEDULE_13", "AT1Sch13-AB-Foreign-TC"),
            "at1-sch15":       ("AT1_SCHEDULE_15", "AT1Sch15-AB-Donations"),
            "at1-sch17":       ("AT1_SCHEDULE_17", "AT1Sch17-AB-AII"),
            "at1-sch21":       ("AT1_SCHEDULE_21", "AT1Sch21-Innovation-Employment-Grant"),
        })
    return out


# =====================================================================
# TRUST T3 — main return + every schedule + provincial T3
# =====================================================================
TRUST_FEDERAL_FORMS = {
    # Main return
    "t3-fill":    ("T3",                  "T3-Trust-Income-Tax-Return"),
    "t3":         ("T3",                  "T3-Trust-Income-Tax-Return"),
    "t3ret":      ("T3",                  "T3-Trust-Income-Tax-Return"),
    # T3 Schedules
    "t3sch1":     ("T3_SCHEDULE_1",       "T3Sch1-Capital-Gains"),
    "t3sch2":     ("T3_SCHEDULE_2",       "T3Sch2-Reserves-Trustee-Transactions"),
    "t3sch3":     ("T3_SCHEDULE_3",       "T3Sch3-Eligible-Capital-Gains"),
    "t3sch5":     ("T3_SCHEDULE_5",       "T3Sch5-Spousal-Trust-Attribution"),
    "t3sch7":     ("T3_SCHEDULE_7",       "T3Sch7-Pension-Benefits"),
    "t3sch8":     ("T3_SCHEDULE_8",       "T3Sch8-Trust-CCA"),
    "t3sch9":     ("T3_SCHEDULE_9",       "T3Sch9-Allocations-Designations"),
    "t3sch10":    ("T3_SCHEDULE_10",      "T3Sch10-Part-XII2-Tax"),
    "t3sch11":    ("T3_SCHEDULE_11",      "T3Sch11-Federal-Tax-Calc"),
    "t3sch12":    ("T3_SCHEDULE_12",      "T3Sch12-AMT"),
}


def _province_trust_forms(province: str) -> dict[str, tuple[str, str]]:
    """Per-province T3 provincial-tax form."""
    code = province.upper()
    return {
        f"t3-{code.lower()}":  (f"FORM_T3_PROV_{code}", f"T3-{code}-Provincial-Tax"),
    }


# =====================================================================
# Backwards-compat — flat FORM_TO_ENGINE dict containing every known form.
# =====================================================================
FORM_TO_ENGINE: dict[str, tuple[str, str]] = dict(PERSONAL_FEDERAL_FORMS)
for _prov in PROVINCE_CRA_CODE:
    FORM_TO_ENGINE.update(_province_personal_forms(_prov))
FORM_TO_ENGINE.update(CORP_FEDERAL_FORMS)
for _prov in PROVINCE_CRA_CODE:
    FORM_TO_ENGINE.update(_province_corp_forms(_prov))
FORM_TO_ENGINE.update(TRUST_FEDERAL_FORMS)
for _prov in PROVINCE_CRA_CODE:
    FORM_TO_ENGINE.update(_province_trust_forms(_prov))

# Province-personal-only — backwards-compat name expected by older callers.
FEDERAL_FORM_TO_ENGINE = PERSONAL_FEDERAL_FORMS


def _build_active_map(return_type: str, province: str) -> dict[str, tuple[str, str]]:
    """Build the form-code → (engine_code, output_stem) map for the given
    return type + filer province.

    return_type: "personal" / "corp" / "trust" (engine convention).
                 Also accepts "corporate" / legacy synonyms.
    """
    rt = (return_type or "personal").lower()
    province = (province or "").upper()

    if rt in ("corp", "corporate", "t2"):
        active = dict(CORP_FEDERAL_FORMS)
        active.update(_province_corp_forms(province))
        return active

    if rt in ("trust", "t3"):
        active = dict(TRUST_FEDERAL_FORMS)
        active.update(_province_trust_forms(province))
        return active

    # default: personal T1
    active = dict(PERSONAL_FEDERAL_FORMS)
    active.update(_province_personal_forms(province))
    return active


def bulk_fill_for_return(doc,
                          source_dir: Path,
                          output_dir: Path,
                          year: Optional[int] = None,
                          return_type: Optional[str] = None) -> list[FillResult]:
    """Fill every cached CRA form for which we have an engine-side counterpart.

    Args:
        doc:        ReturnDoc — uses doc.state.year, doc.state.province, and
                    (if present) doc.state.return_type or doc.engine.return_type.
        source_dir: where downloaded PDFs live (typically forms_cache_dir() / str(year)).
        output_dir: where filled PDFs land. Created if missing.
        year:       overrides doc.state.year if provided.
        return_type: overrides auto-detection. Use "personal" / "corp" / "trust".

    Form codes are looked up via _build_active_map(), which selects the right
    set of forms (personal T1 + schedules, corporate T2 + schedules, trust
    T3 + schedules) plus the filer's province-specific forms.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    results: list[FillResult] = []
    yr = year or doc.state.year

    # Resolve province + return_type from doc if not explicitly passed.
    province = (getattr(doc.state, "province", "") or "").upper()
    if return_type is None:
        return_type = (
            getattr(doc.state, "return_type", None)
            or getattr(getattr(doc, "engine", None), "return_type", None)
            or "personal"
        )

    active_map = _build_active_map(return_type, province)

    for form_code, (engine_code, stem) in active_map.items():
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
