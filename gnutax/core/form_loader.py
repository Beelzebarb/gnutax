"""On-demand form downloader from canada.ca.

Strategy:
  1. Determine the set of forms needed from the open return: T1 + Form_428_{prov}
     + jurisdiction-specific schedules (Sch11 for student, Sch9 for charity, etc.)
  2. For each form, check the local cache (cache_dir / forms / {year} / {form_code}).
  3. If absent, download the PDF from canada.ca using curl_cffi (Chrome
     impersonation — canada.ca TCP-resets curl/PowerShell otherwise).
  4. Store with metadata so we can hit the local copy on next launch.

Async via QThread + signals so the GUI stays responsive while N forms download.

The caller (a download dialog) connects to:
  - progress(form_code, current_bytes, total_bytes)
  - form_done(form_code, local_path)
  - all_done(success_count, fail_count)
  - error(form_code, message)
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from PySide6.QtCore import QObject, QThread, Signal

try:
    from curl_cffi import requests as cc_requests
    HAS_CURL_CFFI = True
except ImportError:
    HAS_CURL_CFFI = False
    cc_requests = None  # type: ignore

from .paths import bundled_forms_dir, forms_cache_dir


# CRA only hosts the CURRENT year's fillable PDFs; older years return 404.
# When a user prepares a return for an older tax year (e.g. doing 2024 in
# May 2026), we fall back to the latest year's layout. The line numbers
# (Line_NNNNN_Amount[0]) are stable across years, so auto-fill still works.
LATEST_AVAILABLE_TAX_YEAR = 2025


# Form-code → canonical canada.ca PDF URL pattern.
# Most CRA T1 forms follow: https://www.canada.ca/content/dam/cra-arc/formspubs/pbg/{code}/{code}-{year2}e.pdf
# This map can grow over time. For unknown codes, we fall back to a discovery
# heuristic against the local docs/extracted index.
CANADA_CA_BASE = "https://www.canada.ca/content/dam/cra-arc/formspubs/pbg"


def derive_pdf_url(form_code: str, year: int) -> str:
    """Construct the canonical fillable-PDF URL for a CRA form.

    Example: T1 General 2025 → https://www.canada.ca/content/dam/cra-arc/formspubs/pbg/5000-r/5000-r-fill-25e.pdf

    form_code: lowercase identifier (e.g. "5000-r", "t1-1", "t2125").
    year: full 4-digit tax year.
    """
    yr2 = f"{year % 100:02d}"
    code = form_code.lower()
    return f"{CANADA_CA_BASE}/{code}/{code}-fill-{yr2}e.pdf"


def derive_alt_pdf_url(form_code: str, year: int) -> str:
    """Some forms only ship as plain (non-fillable) PDFs — try this fallback."""
    yr2 = f"{year % 100:02d}"
    code = form_code.lower()
    return f"{CANADA_CA_BASE}/{code}/{code}-{yr2}e.pdf"


@dataclass
class FormSpec:
    code: str             # "5000-r" / "t2125" / etc.
    title: str = ""       # "T1 General Income Tax and Benefit Return"
    year: int = 2025


# ---------- jurisdiction → required forms ----------

# Each province has its own T1 General PACKAGE on canada.ca with codes
# 500X-r (T1 General), 500X-c (Form 428 / provincial tax), 500X-tc (worksheets/
# credits), 500X-a (province benefits, e.g. ON-BEN). The province-specific
# package is what residents file — it includes federal lines and the
# provincial-tax section together. Federal Schedule numbers stay the same
# across provinces (5000-s3 / 5000-s9 / etc.).
PROVINCE_CODE = {
    "NL": "5001", "PE": "5002", "NS": "5003", "NB": "5004",
    "QC": "5005", "ON": "5006", "MB": "5007", "SK": "5008",
    "AB": "5009", "BC": "5010", "YT": "5011", "NT": "5012",
    "NU": "5013",
}

# Federal-only schedules (line numbers identical across all provincial packages)
FEDERAL_FORMS = ["5000-s3", "5000-s9", "5000-s11", "5000-d1"]


def jurisdiction_bundle(province: str) -> list[str]:
    """Build the canada.ca form-code list for a given province.

    Returns ['{prov}-r', '{prov}-c', '{prov}-tc', ... + federal schedules].
    Province-specific T1 General supersedes the generic 5000-r.
    """
    code = PROVINCE_CODE.get(province)
    bundle: list[str] = []
    if code:
        bundle.append(f"{code}-r")     # province-specific T1 General
        bundle.append(f"{code}-c")     # Form 428 (provincial tax)
        bundle.append(f"{code}-tc")    # provincial worksheets/credits
        if province == "ON":
            bundle.append("5006-a")    # ON-BEN application
    else:
        bundle.append("5000-r")        # generic federal T1
    bundle.extend(FEDERAL_FORMS)
    return bundle


# Backwards-compat alias for code that already imports JURISDICTION_BUNDLE
JURISDICTION_BUNDLE = {prov: jurisdiction_bundle(prov) for prov in PROVINCE_CODE}


def required_forms_for(state) -> list[FormSpec]:
    """Compute the list of forms needed for the open return state.

    Inspects:
      - province → base bundle (province-specific T1 + Form 428 + federal schedules)
      - filing flags (has_dtc_certificate → Sch11; etc. — extensible)
      - slips already entered (T2125 → self-employment; T776 → rental)
    """
    bundle = jurisdiction_bundle(state.province)

    # Flag-driven: tuition / DTC / charity all reference specific schedules.
    if state.filing.get("has_dtc_certificate"):
        # Schedule 11 if claiming tuition; T2201 for the DTC certificate itself.
        bundle.extend(["5000-s11", "t2201"])

    # Slip-driven additions.
    slip_types = {s.get("type", "").upper() for s in state.slips}
    if "T2125" in slip_types or "T2042" in slip_types or "T2121" in slip_types:
        bundle.append("t2125")
    if "T776" in slip_types:
        bundle.append("t776")

    seen: set[str] = set()
    out: list[FormSpec] = []
    for code in bundle:
        if code in seen:
            continue
        seen.add(code)
        out.append(FormSpec(code=code, year=state.year))
    return out


# ---------- cache layout ----------

def cached_path(form_code: str, year: int) -> Optional[Path]:
    """Return the local path if the form PDF is already in cache, else None."""
    base = forms_cache_dir() / str(year) / form_code.lower()
    if not base.exists():
        return None
    pdfs = list(base.glob("*.pdf"))
    return pdfs[0] if pdfs else None


def cache_target(form_code: str, year: int) -> Path:
    base = forms_cache_dir() / str(year) / form_code.lower()
    base.mkdir(parents=True, exist_ok=True)
    yr2 = f"{year % 100:02d}"
    return base / f"{form_code.lower()}-fill-{yr2}e.pdf"


def write_meta(form_code: str, year: int, info: dict) -> None:
    base = forms_cache_dir() / str(year) / form_code.lower()
    base.mkdir(parents=True, exist_ok=True)
    (base / "_meta.json").write_text(json.dumps(info, indent=2), encoding="utf-8")


# ---------- worker ----------

class FormDownloadWorker(QObject):
    """Runs in a worker QThread. Owns curl_cffi session.

    Signals (always emitted from the worker thread, Qt::QueuedConnection
    delivers them to the GUI thread):
      progress(form_code, bytes_done, total_bytes)
      form_done(form_code, local_path_str)
      error(form_code, message)
      all_done(success_count, fail_count)
    """

    progress = Signal(str, int, int)
    form_done = Signal(str, str)
    error = Signal(str, str)
    all_done = Signal(int, int)

    def __init__(self, forms: Iterable[FormSpec]):
        super().__init__()
        self._forms = list(forms)
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        if not HAS_CURL_CFFI:
            for f in self._forms:
                self.error.emit(f.code, "curl_cffi not installed")
            self.all_done.emit(0, len(self._forms))
            return

        success = 0
        failed = 0
        for f in self._forms:
            if self._cancel:
                break
            local = cached_path(f.code, f.year)
            if local is not None:
                self.form_done.emit(f.code, str(local))
                success += 1
                continue
            ok, err = self._download(f)
            if ok:
                success += 1
            else:
                failed += 1
                self.error.emit(f.code, err)
        self.all_done.emit(success, failed)

    def _download(self, spec: FormSpec) -> tuple[bool, str]:
        target = cache_target(spec.code, spec.year)

        # Step 1: Check the bundled cache (docs/forms/) — these are PDFs
        # shipped with GNUTax. If we have ANY year, use it (line numbers are
        # stable across years for our auto-fill purposes).
        bundled_path = self._find_bundled_pdf(spec.code)
        if bundled_path is not None:
            try:
                target.write_bytes(bundled_path.read_bytes())
                write_meta(spec.code, spec.year, {
                    "source": "bundled",
                    "bundled_path": str(bundled_path),
                    "downloaded_at": int(time.time()),
                    "fallback_to_year": LATEST_AVAILABLE_TAX_YEAR if spec.year != LATEST_AVAILABLE_TAX_YEAR else spec.year,
                })
                self.form_done.emit(spec.code, str(target))
                return True, ""
            except Exception as e:
                # Fall through to network attempt
                pass

        # Step 2: Try canada.ca for the requested year, then the latest year.
        urls: list[tuple[str, int]] = []
        urls.append((derive_pdf_url(spec.code, spec.year), spec.year))
        urls.append((derive_alt_pdf_url(spec.code, spec.year), spec.year))
        if spec.year != LATEST_AVAILABLE_TAX_YEAR:
            urls.append((derive_pdf_url(spec.code, LATEST_AVAILABLE_TAX_YEAR), LATEST_AVAILABLE_TAX_YEAR))
            urls.append((derive_alt_pdf_url(spec.code, LATEST_AVAILABLE_TAX_YEAR), LATEST_AVAILABLE_TAX_YEAR))

        last_err = ""
        for url, attempted_year in urls:
            try:
                # curl_cffi >=0.15 returns a Response (not a context manager).
                # Use it directly; no `with` needed.
                resp = cc_requests.get(url, impersonate="chrome", stream=True, timeout=30)
                if resp.status_code == 200:
                    total = int(resp.headers.get("content-length", 0) or 0)
                    downloaded = 0
                    tmp = target.with_suffix(target.suffix + ".part")
                    with open(tmp, "wb") as fh:
                        for chunk in resp.iter_content(chunk_size=64 * 1024):
                            if self._cancel:
                                fh.close()
                                tmp.unlink(missing_ok=True)
                                try:
                                    resp.close()
                                except Exception:
                                    pass
                                return False, "cancelled"
                            if not chunk:
                                continue
                            fh.write(chunk)
                            downloaded += len(chunk)
                            self.progress.emit(spec.code, downloaded, total)
                    try:
                        resp.close()
                    except Exception:
                        pass
                    tmp.replace(target)
                    write_meta(spec.code, spec.year, {
                        "url": url,
                        "downloaded_at": int(time.time()),
                        "bytes": downloaded,
                        "source": "canada.ca",
                        "fallback_to_year": attempted_year,
                    })
                    self.form_done.emit(spec.code, str(target))
                    return True, ""
                else:
                    last_err = f"HTTP {resp.status_code}"
                    try:
                        resp.close()
                    except Exception:
                        pass
            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
                continue
        return False, last_err

    def _find_bundled_pdf(self, form_code: str) -> Optional[Path]:
        """Look up a fillable PDF that ships with GNUTax. Falls back across
        any year suffix — line numbers are stable, so any year's layout
        autofills the same data. Returns the first match or None."""
        base = bundled_forms_dir() / form_code.lower()
        if not base.exists():
            return None
        # Prefer fillable variants
        for pattern in ("*-fill-*.pdf", "*-fill_*.pdf", "*.pdf"):
            for p in sorted(base.glob(pattern)):
                # Skip obvious non-PDFs and zero-byte placeholders
                if p.is_file() and p.stat().st_size > 1024:
                    return p
        return None


class FormDownloadController(QObject):
    """Owns the worker thread; the GUI talks to this object."""

    progress = Signal(str, int, int)
    form_done = Signal(str, str)
    error = Signal(str, str)
    all_done = Signal(int, int)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)
        self._thread: Optional[QThread] = None
        self._worker: Optional[FormDownloadWorker] = None

    def start(self, forms: Iterable[FormSpec]) -> None:
        if self._thread is not None and self._thread.isRunning():
            return
        self._thread = QThread()
        self._worker = FormDownloadWorker(list(forms))
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self.progress)
        self._worker.form_done.connect(self.form_done)
        self._worker.error.connect(self.error)
        self._worker.all_done.connect(self._on_all_done)
        self._thread.start()

    def cancel(self) -> None:
        if self._worker is not None:
            self._worker.cancel()

    def _on_all_done(self, success: int, failed: int) -> None:
        self.all_done.emit(success, failed)
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait()
            self._thread = None
            self._worker = None
