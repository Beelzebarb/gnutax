"""GNUTax binary build driver — PyInstaller, Nuitka, Inno Setup installer.

Usage:
    python build.py pyinstaller             # PyInstaller onefile (windowed)
    python build.py pyinstaller --debug     # PyInstaller with console attached
    python build.py nuitka                  # Nuitka onefile (smaller, faster)
    python build.py nuitka-standalone       # Nuitka standalone folder (fastest startup)
    python build.py installer               # Windows installer (.exe via Inno Setup)
    python build.py clean                   # remove build artifacts

Outputs land in dist-bin/ (kept separate from engine's data/personal/).

Backend trade-offs:
    PyInstaller onefile     ── Easiest to ship; cold-start ~2-4s while it
                                extracts to a temp dir; ~100 MB binary.
    Nuitka onefile          ── Smaller (~70 MB), startup similar to PyInstaller
                                because of the same temp-extract pattern, but
                                steady-state runs faster (real compilation).
    Nuitka standalone       ── Fastest cold-start (~0.5s); ships as a folder
                                of files instead of a single .exe; recommended
                                if you can distribute a zip.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "GNUTax"
# Nuitka names the output folder after the entry script (--output-filename
# only renames the .exe inside). So the entry shim is named GNUTax.py to
# get a clean GNUTax.dist/ output folder.
ENTRY = ROOT / f"{APP_NAME}.py"
DIST_BIN = ROOT / "dist-bin"
BUILD_DIR = ROOT / "build"


# Bundled data — what the running binary needs at runtime.
#
#   data/rates/      federal + provincial rate tables, indexation factors
#   data/personal/   personal forms (T1 + schedules + Form 428 per province)
#   data/corp/       corporate forms (T2 + schedules + provincial T2 + CO-17 + AT1)
#   data/trust/      trust forms (T3 + schedules + provincial T3)
#   gnutax/resources/  QSS themes
#
# NOT bundled:
#   docs/  ── 1.4+ GB of CRA reference PDFs, crawled HTML guides, and the
#             extraction corpus that built lib/. Engine reads from data/ only.
#   lib/   ── declarative form sources + build pipeline. Compiled into
#             data/ at build time; never read at runtime.
DATA_BUNDLES = [
    ("data",             "data"),
    ("gnutax/resources", "gnutax/resources"),
]


# Modules PyInstaller's static analyser may miss (dynamic imports inside
# wizard.py + lazy widget imports). Nuitka's --include-package=gnutax walks
# the whole package tree so it doesn't need this list.
PYINSTALLER_HIDDEN_IMPORTS = [
    # core engine
    "engine.compute", "engine.formula", "engine.trace",
    # heavy third-party with C extensions / data files
    "curl_cffi", "curl_cffi.requests",
    "pypdf", "pypdf.generic",
    "pikepdf", "pikepdf._core",
    "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineCore",
    # GUI top-level
    "gnutax.wizard", "gnutax.cra_browser",
    # wizard pages — personal
    "gnutax.wizard_pages.welcome",
    "gnutax.wizard_pages.personal",
    "gnutax.wizard_pages.carryover",
    "gnutax.wizard_pages.t4",
    "gnutax.wizard_pages.other_slips",
    "gnutax.wizard_pages.deductions_retirement",
    "gnutax.wizard_pages.deductions_work",
    "gnutax.wizard_pages.deductions_other",
    "gnutax.wizard_pages.credits_education",
    "gnutax.wizard_pages.credits_medical",
    "gnutax.wizard_pages.credits_home_life",
    "gnutax.wizard_pages.credits_pension_other",
    "gnutax.wizard_pages.benefits",
    "gnutax.wizard_pages.other_forms",
    "gnutax.wizard_pages.review",
    "gnutax.wizard_pages.forms",
    "gnutax.wizard_pages.autofill",
    "gnutax.wizard_pages.done",
    "gnutax.wizard_pages._qna_base",
    # wizard pages — corporate / trust
    "gnutax.wizard_pages_corp.welcome_corp",
    "gnutax.wizard_pages_corp.identification_corp",
    "gnutax.wizard_pages_corp.financials_corp",
    "gnutax.wizard_pages_corp.review_corp",
    "gnutax.wizard_pages_corp.autofill_corp",
    "gnutax.wizard_pages_corp.done_corp",
    "gnutax.wizard_pages_trust.welcome_trust",
    "gnutax.wizard_pages_trust.identification_trust",
    "gnutax.wizard_pages_trust.income_trust",
    "gnutax.wizard_pages_trust.review_trust",
    "gnutax.wizard_pages_trust.autofill_trust",
    "gnutax.wizard_pages_trust.done_trust",
    # explainer + reusable widgets that get imported lazily
    "gnutax.widgets.line_explainer",
    "gnutax.widgets.explain_button",
    "gnutax.widgets.value_label",
    "gnutax.widgets.qna_field",
    "gnutax.widgets.benefits_panel",
    "gnutax.widgets.noa_calibrate_panel",
    "gnutax.widgets.slips_panel",
    "gnutax.widgets.slip_form_dialog",
    "gnutax.widgets.title_bar",
    # MDI form panels
    "gnutax.forms.base",
    "gnutax.forms.filing_info",
    "gnutax.forms.summary",
]

PYINSTALLER_EXCLUDES = ["pytest", "tkinter", "test"]


def write_entry_shim() -> None:
    """Tiny launcher script (PyInstaller wants a real file, not -m)."""
    if ENTRY.exists():
        return
    ENTRY.write_text(
        "from gnutax.app import run\n"
        "import sys\n"
        "sys.exit(run())\n",
        encoding="utf-8",
    )


# -----------------------------------------------------------------------
# Sanity checks before building
# -----------------------------------------------------------------------

def sanity_check() -> int:
    """Verify the compiled data/ subdirectories exist before kicking off a long build."""
    missing = []
    for name in ("data/personal", "data/corp", "data/trust"):
        path = ROOT / name
        if not path.exists() or not any(path.iterdir()):
            missing.append(name)
    if missing:
        print(f"ERROR: missing or empty data directories: {', '.join(missing)}")
        print("       Run lib/_generate_dist*.py to compile them first.")
        return 1
    rates = ROOT / "data" / "rates"
    if not rates.exists() or not any(rates.glob("*.json")):
        print(f"ERROR: missing data/rates/*.json — run lib/_build_rates_v2.py first")
        return 1
    return 0


# -----------------------------------------------------------------------
# PyInstaller
# -----------------------------------------------------------------------

def build_pyinstaller(debug: bool = False) -> int:
    write_entry_shim()
    sep = ";" if sys.platform.startswith("win") else ":"
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--name", APP_NAME,
        "--workpath", str(BUILD_DIR / "pyi"),
        "--distpath", str(DIST_BIN),
        "--specpath", str(BUILD_DIR),
    ]
    if not debug:
        cmd.append("--windowed")    # no console attached
    for src, dest in DATA_BUNDLES:
        cmd += ["--add-data", f"{src}{sep}{dest}"]
    for hidden in PYINSTALLER_HIDDEN_IMPORTS:
        cmd += ["--hidden-import", hidden]
    for excl in PYINSTALLER_EXCLUDES:
        cmd += ["--exclude-module", excl]
    cmd.append(str(ENTRY))
    print(">", " ".join(cmd))
    return subprocess.call(cmd)


# -----------------------------------------------------------------------
# Nuitka — onefile + standalone share most of the args
# -----------------------------------------------------------------------

def _nuitka_common_args(onefile: bool) -> list[str]:
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",                              # always standalone; --onefile adds packing
        "--enable-plugin=pyside6",                   # core PySide6 + QtWebEngine
        # Whole-package inclusion — Nuitka walks the tree so we don't have to
        # enumerate every wizard sub-page like PyInstaller does.
        "--include-package=gnutax",
        "--include-package=engine",
        # Third-party with C extensions / runtime data
        "--include-package=curl_cffi",
        "--include-package-data=curl_cffi",          # CA bundle, .pyd shims
        "--include-package=pypdf",
        "--include-package=pikepdf",
        "--include-package-data=pikepdf",            # bundled qpdf binaries
        # Output
        f"--output-dir={DIST_BIN}",
        f"--output-filename={APP_NAME}",
        # Smaller binary
        "--remove-output",                           # delete the build/ tree on success
        "--lto=yes",                                 # link-time optimisation
    ]
    if sys.platform.startswith("win"):
        cmd.append("--windows-console-mode=disable")
        # Optional: --windows-icon-from-ico=... if we add an .ico later
    elif sys.platform == "darwin":
        cmd.append("--macos-create-app-bundle")
    if onefile:
        cmd.append("--onefile")
    return cmd


def build_nuitka_onefile() -> int:
    write_entry_shim()
    cmd = _nuitka_common_args(onefile=True)
    for src, dest in DATA_BUNDLES:
        cmd.append(f"--include-data-dir={src}={dest}")
    cmd.append(str(ENTRY))
    print(">", " ".join(cmd))
    return subprocess.call(cmd)


def build_nuitka_standalone() -> int:
    """Folder-style build — fastest startup, ship as a zip."""
    write_entry_shim()
    cmd = _nuitka_common_args(onefile=False)
    for src, dest in DATA_BUNDLES:
        cmd.append(f"--include-data-dir={src}={dest}")
    cmd.append(str(ENTRY))
    print(">", " ".join(cmd))
    return subprocess.call(cmd)


# -----------------------------------------------------------------------
# Windows installer (Inno Setup)
# -----------------------------------------------------------------------

def _find_iscc() -> Path | None:
    """Locate the Inno Setup compiler (ISCC.exe). Returns None if not found.

    Lookup order:
      1. ISCC.exe on PATH
      2. %LOCALAPPDATA%\\Programs\\Inno Setup 6\\ — winget per-user install (default)
      3. C:\\Program Files (x86)\\Inno Setup 6\\ — manual installer (32-bit)
      4. C:\\Program Files\\Inno Setup 6\\ — manual installer (64-bit)
    """
    import os
    on_path = shutil.which("iscc") or shutil.which("ISCC")
    if on_path:
        return Path(on_path)
    candidates = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Programs" / "Inno Setup 6" / "ISCC.exe")
        candidates.append(Path(local_app_data) / "Programs" / "Inno Setup 5" / "ISCC.exe")
    candidates.extend([
        Path("C:/Program Files (x86)/Inno Setup 6/ISCC.exe"),
        Path("C:/Program Files/Inno Setup 6/ISCC.exe"),
        Path("C:/Program Files (x86)/Inno Setup 5/ISCC.exe"),
    ])
    for c in candidates:
        if c.exists():
            return c
    return None


def build_installer() -> int:
    """Build a Windows installer using Inno Setup.

    Pipeline:
      1. Build nuitka-standalone if dist-bin/GNUTax.dist/ doesn't exist.
      2. Locate ISCC.exe (Inno Setup compiler).
      3. Run iscc on installer/installer.iss.
      4. The installer lands at dist-bin/GNUTaxSetup-<version>-win64.exe.
    """
    if not sys.platform.startswith("win"):
        print("ERROR: Windows installer can only be built on Windows.")
        return 1

    iss_path = ROOT / "installer" / "installer.iss"
    if not iss_path.exists():
        print(f"ERROR: missing installer script at {iss_path}")
        return 1

    # Step 1: ensure the standalone build exists
    standalone = DIST_BIN / "GNUTax.dist"
    if not standalone.exists():
        print(f"Standalone build not found at {standalone}.")
        print("Running nuitka-standalone first...")
        rc = build_nuitka_standalone()
        if rc != 0:
            print("ERROR: nuitka-standalone build failed.")
            return rc

    # Step 2: find Inno Setup
    iscc = _find_iscc()
    if iscc is None:
        print("ERROR: Inno Setup not found.")
        print("       Install via:  winget install JRSoftware.InnoSetup")
        print("       Or download:  https://jrsoftware.org/isdl.php")
        return 1

    # Step 3: run iscc
    cmd = [str(iscc), "/Q", str(iss_path)]
    print(">", " ".join(cmd))
    rc = subprocess.call(cmd)
    if rc != 0:
        print(f"ERROR: ISCC returned {rc}")
        return rc

    # Step 4: report the output
    setups = sorted(DIST_BIN.glob("GNUTaxSetup-*-win64.exe"),
                    key=lambda p: p.stat().st_mtime, reverse=True)
    if setups:
        installer_path = setups[0]
        size_mb = installer_path.stat().st_size / 1024 / 1024
        print()
        print(f"  Installer built: {installer_path} ({size_mb:.1f} MB)")
    return 0


# -----------------------------------------------------------------------
# Clean
# -----------------------------------------------------------------------

def clean() -> None:
    for p in [BUILD_DIR, DIST_BIN, ROOT / "__pycache__"]:
        if p.exists():
            print(f"rm -rf {p}")
            shutil.rmtree(p, ignore_errors=True)
    if ENTRY.exists():
        ENTRY.unlink()
    # PyInstaller spec file
    for f in ROOT.glob("*.spec"):
        f.unlink()
    # Nuitka leftover
    for d in ROOT.glob("*.build"):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    for d in ROOT.glob("*.dist"):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)


# -----------------------------------------------------------------------
# Entry point
# -----------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="GNUTax binary build driver")
    ap.add_argument(
        "backend",
        choices=["pyinstaller", "nuitka", "nuitka-standalone", "installer", "clean"],
        nargs="?", default="pyinstaller",
        help="build backend, 'installer' (Windows-only), or 'clean'",
    )
    ap.add_argument("--debug", action="store_true",
                    help="(pyinstaller only) build with console attached")
    ap.add_argument("--skip-checks", action="store_true",
                    help="skip pre-build sanity checks")
    args = ap.parse_args()

    if args.backend == "clean":
        clean()
        return 0

    if not args.skip_checks:
        rc = sanity_check()
        if rc != 0:
            return rc

    DIST_BIN.mkdir(exist_ok=True)
    if args.backend == "pyinstaller":
        return build_pyinstaller(debug=args.debug)
    if args.backend == "nuitka":
        return build_nuitka_onefile()
    if args.backend == "nuitka-standalone":
        return build_nuitka_standalone()
    if args.backend == "installer":
        return build_installer()
    return 1


if __name__ == "__main__":
    sys.exit(main())
