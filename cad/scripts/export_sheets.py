"""Eksport arkuszy SVG do PDF i PNG przez headless Microsoft Edge (Windows) lub Chrome/Chromium.
Użycie: python export_sheets.py [plik.svg ...]
"""
import os
import sys
import glob
import shutil
import subprocess
import tempfile
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
SIZES = {"A1": (841, 594, 200), "A2": (594, 420, 250), "A3": (420, 297, 300)}


def find_browser():
    cands = [os.environ.get("K7_BROWSER", "")]
    if os.name == "nt":
        cands += [shutil.which("msedge") or "",
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    cands += [shutil.which(n) or "" for n in ("msedge", "google-chrome", "chromium", "chromium-browser")]
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit("Nie znaleziono Edge/Chrome")


def fmt_of(svg):
    n = os.path.basename(svg).upper()
    for f in SIZES:
        if "_%s" % f in n:
            return f
    return "A3"


def run(browser, args):
    base = [browser, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=20000",
            "--user-data-dir=%s" % tempfile.mkdtemp(prefix="k7edge")]
    for attempt in range(3):
        try:
            subprocess.run(base + args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=300)
            return
        except subprocess.TimeoutExpired:
            print("  przekroczony czas przeglądarki, ponawiam (%d)" % (attempt + 1))
    raise RuntimeError("przeglądarka nie wygenerowała pliku")


def export(svg, browser):
    f = fmt_of(svg)
    wmm, hmm, dpi = SIZES[f]
    base = os.path.splitext(svg)[0]
    uri = pathlib.Path(svg).resolve().as_uri()
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="k7sheet"))
    pdf_html = tmp / "pdf.html"
    pdf_html.write_text("""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
@page { size: %dmm %dmm; margin: 0 }
html,body { margin:0; padding:0; background:#0b1f3a; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
img { display:block; width:%dmm; height:%dmm; }
</style></head><body><img src="%s"></body></html>""" % (wmm, hmm, wmm, hmm, uri), encoding="utf-8")
    pw = round(wmm / 25.4 * dpi)
    ph = round(hmm / 25.4 * dpi)
    png_html = tmp / "png.html"
    png_html.write_text("""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body { margin:0; padding:0; overflow:hidden; background:#0b1f3a; }
img { display:block; width:%dpx; height:%dpx; }
</style></head><body><img src="%s"></body></html>""" % (pw, ph, uri), encoding="utf-8")
    run(browser, ["--allow-file-access-from-files", "--print-to-pdf=%s" % (base + ".pdf"), png_html.as_uri() if False else pdf_html.as_uri()])
    run(browser, ["--allow-file-access-from-files", "--force-device-scale-factor=1", "--window-size=%d,%d" % (pw, ph),
                  "--screenshot=%s" % (base + ".png"), png_html.as_uri()])
    shutil.rmtree(tmp, ignore_errors=True)
    print("%s -> PDF %.1f MB, PNG %dx%d (%d DPI)" % (os.path.basename(svg), os.path.getsize(base + ".pdf") / 1e6, pw, ph, dpi))


def main():
    files = sys.argv[1:] or sorted(glob.glob(str(ROOT / "presentation" / "blueprints" / "*.svg")) + glob.glob(str(ROOT / "presentation" / "exploded" / "*.svg")))
    b = find_browser()
    print("Przeglądarka:", b)
    for f in files:
        export(f, b)


if __name__ == "__main__":
    main()
