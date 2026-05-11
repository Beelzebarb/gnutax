"""Diagnostic: list all form-field names in a CRA PDF and show which ones
our regex would match. Useful for debugging why fill_form produced an
empty PDF — tells us whether the regex matches OR whether pypdf can even
see the fields at all.

Usage:
    python diagnose_pdf.py "%LOCALAPPDATA%\\GNUTax\\Cache\\forms\\2025\\5006-r"
    python diagnose_pdf.py path\\to\\some.pdf
"""
import re
import sys
from pathlib import Path

import pypdf

LINE_FIELD_RE = re.compile(r"Line_(\d+)_Amount", re.IGNORECASE)


def diagnose(pdf_path: Path) -> None:
    print(f"\n=== {pdf_path} ===")
    print(f"  size: {pdf_path.stat().st_size / 1024:.1f} KB")

    reader = pypdf.PdfReader(str(pdf_path))
    print(f"  pages: {len(reader.pages)}")

    fields = reader.get_form_text_fields() or {}
    print(f"  form fields: {len(fields)}")

    if not fields:
        print("  ⚠  PDF has NO form fields visible to pypdf.")
        print("     Either it's not a fillable PDF, or pypdf can't read its AcroForm.")
        # Try the older API
        try:
            obj = reader.get_fields() or {}
            print(f"  (older API) get_fields() found: {len(obj)}")
            if obj:
                for name in list(obj.keys())[:10]:
                    print(f"     {name}")
        except Exception as e:
            print(f"  (older API failed: {e})")
        return

    matching = []
    non_matching = []
    for name in fields:
        if LINE_FIELD_RE.search(name):
            matching.append(name)
        else:
            non_matching.append(name)

    print(f"  fields matching Line_NNNNN_Amount regex: {len(matching)}")
    for name in matching[:10]:
        m = LINE_FIELD_RE.search(name)
        line_num = m.group(1) if m else "?"
        print(f"     {name}  → line {line_num}")
    if len(matching) > 10:
        print(f"     ... +{len(matching)-10} more")

    print(f"  fields NOT matching regex: {len(non_matching)}")
    for name in non_matching[:15]:
        print(f"     {name}")
    if len(non_matching) > 15:
        print(f"     ... +{len(non_matching)-15} more")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    target = Path(sys.argv[1])
    if not target.exists():
        print(f"Not found: {target}")
        sys.exit(1)
    if target.is_dir():
        pdfs = list(target.glob("*.pdf"))
        if not pdfs:
            print(f"No PDFs in {target}")
            sys.exit(1)
        for p in pdfs:
            diagnose(p)
    else:
        diagnose(target)


if __name__ == "__main__":
    main()
