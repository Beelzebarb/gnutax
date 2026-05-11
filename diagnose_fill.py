"""Diagnostic: run fill_form() directly against a cached PDF and print
EVERY warning. Bypasses the GUI so we can see exactly what's failing.

Usage:
    python diagnose_fill.py
"""
import os
import sys
from pathlib import Path

from gnutax.core.return_doc import ReturnDoc, ReturnState
from gnutax.core.pdf_fill import fill_form
from engine.compute import Engine


def main():
    # Build a realistic test doc — Ontario single-T4 filer
    eng = Engine(year=2025, return_type="personal")
    doc = ReturnDoc(
        state=ReturnState(
            year=2025,
            province="ON",
            filing={
                "first_name": "Test",
                "last_name": "Filer",
                "marital_status": "single",
                "age": 35,
                "sin": "000 000 000",
                "address1": "123 Test St",
                "city": "Toronto",
                "postal_code": "M5V 1A1",
                "dob": "1990-01-01",
            },
        ),
        engine=eng,
    )
    doc.state.slips.append({"type": "T4", "boxes": {"14": 50000, "22": 5000}})
    doc.invalidate()

    # Find the cached T1 PDF
    cache = Path(os.environ.get("LOCALAPPDATA", "")) / "GNUTax" / "Cache" / "forms" / "2025"
    print(f"Looking in: {cache}")
    if not cache.exists():
        print("  Cache folder doesn't exist — run the wizard's Forms step first")
        return 1

    candidates = list(cache.glob("5006-r/*.pdf")) or list(cache.glob("5000-r/*.pdf"))
    if not candidates:
        print(f"  No T1 PDF found in {cache}")
        print(f"  Contents: {[p.name for p in cache.iterdir()]}")
        return 1

    src = candidates[0]
    dest = Path("diagnose_filled_T1.pdf")
    print(f"Source: {src}")
    print(f"Dest:   {dest}")
    print()

    result = fill_form(src, dest, doc, form_code="T1")

    print("=" * 70)
    print("RESULT")
    print("=" * 70)
    print(f"  field_count:      {result.field_count}")
    print(f"  line_field_count: {result.line_field_count}")
    print(f"  filled_count:     {result.filled_count}")
    print(f"  skipped_no_value: {result.skipped_no_value}")
    print(f"  unmapped:         {len(result.unmapped)}")
    print(f"  warnings:         {len(result.warnings)}")
    print()
    if result.warnings:
        print("WARNINGS:")
        for w in result.warnings:
            print(f"  • {w}")
    else:
        print("  (no warnings)")
    print()

    # Validate the output is actually filled
    import pypdf
    r = pypdf.PdfReader(str(dest))
    fields = r.get_form_text_fields() or {}
    non_empty = {k: v for k, v in fields.items() if v not in (None, "", "0", "0.00")}
    print(f"Output PDF has {len(fields)} form fields, {len(non_empty)} with non-empty values.")
    print("Sample filled fields:")
    for k, v in list(non_empty.items())[:10]:
        print(f"   {k} = {v!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
