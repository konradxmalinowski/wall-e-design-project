"""KOMPAKT-7 - kontrola jakości modelu, eksportu i rysunków. Wynik w konsoli.
Użycie: FreeCADCmd qa_check.py
"""
import os
import re
import sys
import glob
import fnmatch
import struct

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.environ.get("K7_SCRIPTS", os.getcwd())
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402

SRC = os.path.join(ROOT, "cad", "source", "KOMPAKT-7.FCStd")
STP = os.path.join(ROOT, "cad", "exports", "KOMPAKT-7.step")
BP = os.path.join(ROOT, "presentation", "blueprints")
EX = os.path.join(ROOT, "presentation", "exploded")

# Zamierzone styki / wcisk: (wzorzec typu A, wzorzec typu B, uzasadnienie)
WHITELIST = [
    ("Przewód*", "Dławik*", "przewód wchodzi w dławik"),
    ("Przewód kamery", "Segment masztu 3", "przewód wchodzi w dławik zintegrowany z segmentem"),
    ("Przewód kamery", "Pokrywa tylna kamery", "przewód wchodzi w dławik pokrywy"),
]
TOL = 1e-3

results = []


def report(name, ok, detail=""):
    results.append((name, ok))
    print("[%s] %s %s" % ("OK " if ok else "BŁĄD", name, detail))


def whitelisted(ta, tb):
    for a, b, _ in WHITELIST:
        if (fnmatch.fnmatch(ta, a) and fnmatch.fnmatch(tb, b)) or (fnmatch.fnmatch(tb, a) and fnmatch.fnmatch(ta, b)):
            return True
    return False


def main():
    doc = App.openDocument(SRC)
    feats = [o for o in doc.Objects if o.TypeId == "Part::Feature"]
    print("Model: %s, części (obiekty): %d" % (SRC, len(feats)))
    bad = [o.Name for o in feats if not o.Shape.isValid()]
    report("isValid() wszystkich części", not bad, ", ".join(bad[:10]))
    empty = [o.Name for o in feats if o.Shape.isNull() or not o.Shape.Solids or any(s.Volume <= 1e-6 for s in o.Shape.Solids)]
    report("brak pustych brył", not empty, ", ".join(empty[:10]))
    sol = []
    for o in feats:
        for s in o.Shape.Solids:
            sol.append((o.Name, o.Typ, s, s.BoundBox))
    nsol = len(sol)
    vol = sum(s.Volume for _, _, s, _ in sol)
    print("Bryły: %d, objętość całkowita: %.1f cm3" % (nsol, vol / 1000))

    # kolizje
    hits = []
    checked = 0
    sol.sort(key=lambda t: t[3].XMin)
    for i in range(nsol):
        na, ta, sa, ba = sol[i]
        for j in range(i + 1, nsol):
            nb, tb, sb, bb = sol[j]
            if bb.XMin > ba.XMax:
                break
            if na == nb:
                continue
            if bb.YMin > ba.YMax or bb.YMax < ba.YMin or bb.ZMin > ba.ZMax or bb.ZMax < ba.ZMin:
                continue
            checked += 1
            try:
                v = sa.common(sb).Volume
            except Exception:
                v = -1
            if v > TOL or v < 0:
                if whitelisted(ta, tb):
                    continue
                hits.append((v, na, nb))
    hits.sort(reverse=True)
    report("kolizje (common > %.0e mm3, %d par sprawdzonych bbox)" % (TOL, checked), not hits, "liczba: %d" % len(hits))
    for v, a, b in hits[:200]:
        print("     %-34s x %-34s %.3f mm3" % (a, b, v))
    print("   Biała lista zamierzonych styków:")
    for a, b, why in WHITELIST:
        print("     %s <-> %s : %s" % (a, b, why))

    # STEP
    if os.path.exists(STP):
        sh = Part.read(STP)
        s2 = sh.Solids
        v2 = sum(s.Volume for s in s2)
        dv = abs(v2 - vol) / vol * 100
        report("ponowny import STEP (Part.read)", len(s2) == nsol and dv < 0.1, "bryły %d/%d, różnica objętości %.4f%%" % (len(s2), nsol, dv))
    else:
        report("plik STEP istnieje", False)

    # bounding box całości vs wymiary na arkuszach
    bb = App.BoundBox()
    for o in feats:
        bb.add(o.Shape.BoundBox)
    print("Gabaryt modelu [mm]: X %.1f, Y %.1f, Z %.1f" % (bb.XLength, bb.YLength, bb.ZLength))
    svgs = sorted(glob.glob(os.path.join(BP, "*.svg"))) + sorted(glob.glob(os.path.join(EX, "*.svg")))
    if svgs:
        ok_all = True
        nd = 0
        for f in svgs:
            txt = open(f, encoding="utf-8").read()
            for m in re.finditer(r'data-dim="([^"]+)" data-ref="([^"]+)"', txt):
                val, ref = float(m.group(1)), m.group(2)
                exp = None
                if ref.startswith("bbox:"):
                    _, scope, ax = ref.split(":")
                    sb = App.BoundBox()
                    for o in feats:
                        if scope == "ALL" or o.Zespol == scope:
                            sb.add(o.Shape.BoundBox)
                    exp = {"X": sb.XLength, "Y": sb.YLength, "Z": sb.ZLength}[ax]
                elif ref.startswith("obj:"):
                    _, name, ax = ref.split(":")
                    ob = doc.getObject(name)
                    exp = {"X": ob.Shape.BoundBox.XLength, "Y": ob.Shape.BoundBox.YLength, "Z": ob.Shape.BoundBox.ZLength,
                           "D": ob.Shape.BoundBox.ZLength}[ax]
                elif ref.startswith("val:"):
                    exp = float(ref.split(":")[1])
                nd += 1
                if exp is None or abs(round(exp) - val) > 0.6:
                    ok_all = False
                    print("     niezgodny wymiar %s: arkusz %s, model %s (%s)" % (os.path.basename(f), val, exp, ref))
        report("wymiary na arkuszach = model (%d wymiarów, %d arkuszy)" % (nd, len(svgs)), ok_all and nd > 0)
    else:
        report("arkusze SVG istnieją", False)

    # PDF / PNG
    for sub in (BP, EX):
        for svg in sorted(glob.glob(os.path.join(sub, "*.svg"))):
            base = os.path.splitext(svg)[0]
            for ext in (".pdf", ".png"):
                f = base + ext
                report("plik %s" % os.path.relpath(f, ROOT), os.path.exists(f) and os.path.getsize(f) > 0)
            png = base + ".png"
            if os.path.exists(png):
                with open(png, "rb") as fh:
                    head = fh.read(24)
                w, h = struct.unpack(">II", head[16:24])
                a1 = "A1" in os.path.basename(base) or "MASTER" in base.upper()
                mm = (841, 594) if a1 else (420, 297)
                dpi = w / (mm[0] / 25.4)
                need = 195 if a1 else 295
                report("rozdzielczość %s" % os.path.basename(png), dpi >= need, "%dx%d px = %.0f DPI" % (w, h, dpi))
    nok = sum(1 for _, ok in results if not ok)
    print("PODSUMOWANIE QA: %d testów, %d błędów" % (len(results), nok))


main()
