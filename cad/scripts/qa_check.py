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


def bbval(bb, ax):
    return {"X": bb.XLength, "Y": bb.YLength, "Z": bb.ZLength, "XMIN": bb.XMin, "YMIN": bb.YMin, "ZMIN": bb.ZMin,
            "XC": bb.Center.x, "YC": bb.Center.y, "ZC": bb.Center.z}[ax]


def arm_pl():
    sys.path.insert(0, os.path.join(ROOT, "design"))
    from params import P
    a = P.arm
    c = App.Vector(a.shoulder_x, P.body.W / 2 + a.shoulder_y_off, a.shoulder_z)
    return App.Placement(App.Vector(0, 0, 0), App.Rotation(App.Vector(0, 1, 0), a.pitch_deg), c)


def ref_value(doc, feats, ref):
    """Wartość wymiaru odczytana niezależnie z modelu na podstawie odnośnika z arkusza."""
    p = ref.split(":")
    kind = p[0]
    if kind == "bbox":
        sb = App.BoundBox()
        for o in feats:
            if p[1] == "ALL" or o.Zespol == p[1]:
                sb.add(o.Shape.optimalBoundingBox())
        return bbval(sb, p[2])
    if kind == "obj":
        return bbval(doc.getObject(p[1]).Shape.optimalBoundingBox(), p[2])
    if kind == "dist":
        a = doc.getObject(p[1]).Shape.optimalBoundingBox().Center
        b = doc.getObject(p[2]).Shape.optimalBoundingBox().Center
        return abs({"X": a.x - b.x, "Y": a.y - b.y, "Z": a.z - b.z}[p[3]])
    if kind in ("arm", "armall"):
        pl = arm_pl()
        sb = App.BoundBox()
        objs = [doc.getObject(p[1])] if kind == "arm" else [o for o in feats if o.Zespol == p[1] and o.Ruchoma]
        for o in objs:
            s = o.Shape.copy()
            s.transformShape(pl.toMatrix())
            sb.add(s.optimalBoundingBox())
        return bbval(sb, p[2])
    if kind == "val":
        return float(p[1])
    return None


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
        bb.add(o.Shape.optimalBoundingBox())
    print("Gabaryt modelu [mm]: X %.1f, Y %.1f, Z %.1f" % (bb.XLength, bb.YLength, bb.ZLength))
    svgs = sorted(glob.glob(os.path.join(BP, "*.svg"))) + sorted(glob.glob(os.path.join(EX, "*.svg")))
    if svgs:
        ok_all = True
        nd = 0
        for f in svgs:
            txt = open(f, encoding="utf-8").read()
            for m in re.finditer(r'data-dim="([^"]+)" data-ref="([^"]+)"', txt):
                val, ref = float(m.group(1)), m.group(2)
                exp = ref_value(doc, feats, ref)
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
                nm = os.path.basename(base).upper()
                fmt = "A1" if "_A1" in nm else ("A2" if "_A2" in nm else "A3")
                mm = {"A1": (841, 594), "A2": (594, 420), "A3": (420, 297)}[fmt]
                dpi = w / (mm[0] / 25.4)
                need = {"A1": 195, "A2": 245, "A3": 295}[fmt]
                report("rozdzielczość %s" % os.path.basename(png), dpi >= need, "%dx%d px = %.0f DPI" % (w, h, dpi))
    nok = sum(1 for _, ok in results if not ok)
    print("PODSUMOWANIE QA: %d testów, %d błędów" % (len(results), nok))


main()
