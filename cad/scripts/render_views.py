"""Render podglądowy (GUI FreeCAD, offscreen/Xvfb): kolory lakieru + zrzuty widoków.
Zapisuje też kolory w FCStd (GuiDocument.xml), żeby model w GUI wyglądał jak w renderze.
Użycie:  xvfb-run freecad cad/scripts/render_views.py   (Windows: FreeCAD.exe render_views.py)
"""
import os
import sys
import FreeCAD as App
import FreeCADGui as Gui

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.environ.get("K7_SCRIPTS", os.getcwd())
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "cad", "source", "KOMPAKT-7.FCStd")
OUT = os.environ.get("K7_RENDER_OUT", os.path.join(ROOT, "presentation", "renders"))
os.makedirs(OUT, exist_ok=True)

YELLOW = (0.86, 0.66, 0.12)
YELLOW_W = (0.78, 0.60, 0.16)
STEEL = (0.55, 0.56, 0.58)
DARK = (0.18, 0.18, 0.19)
RUBBER = (0.10, 0.10, 0.10)
GLASS = (0.10, 0.22, 0.30)
COPPER = (0.55, 0.32, 0.15)


def color_for(o):
    t = (getattr(o, "Typ", "") or "").lower()
    n = o.Name.lower()
    if any(k in t for k in ("śrub", "wkręt", "nit", "sworz", "oś ", "oś", "zawias", "prowadnic", "tłoczysk", "dławik", "pierścień", "obejm", "zębnik")):
        return STEEL
    if any(k in t for k in ("soczewk", "szyba", "element optyczny", "klosz")):
        return GLASS
    if any(k in t for k in ("przewód",)):
        return DARK
    if any(k in t for k in ("ogniwo", "koło", "rolka", "kołpak", "wał", "piast")):
        return DARK
    if any(k in t for k in ("rama trapez", "wspornik mocowania", "przekładni", "silnik", "napinacz", "segment masztu", "kołnierz", "płyta ścierna", "płyta dociskowa", "ściana", "słupek", "lamela", "tabliczka", "przesłona", "emiter", "antena", "sprężyn", "rdzeń", "pręt", "tulejka", "osłona reflektora", "płyta podwozia", "segment wskaźnika", "moduł baterii", "zaczep holowniczy", "osłona lampy", "suwak", "cylinder siłownika", "pokrywa tylna kamery")):
        return STEEL if "segment wskaźnika" not in t and "moduł baterii" not in t else ((0.2, 0.55, 0.25) if "segment" in t else (0.2, 0.25, 0.3))
    if "błotnik" in t or "płyta ochronna" in t or "zderzak" in t or "wzmocnienie" in t:
        return YELLOW_W
    return YELLOW


_LOG = open(os.path.join(os.environ.get("TEMP", "/tmp"), "k7_render.log"), "w")


def log(*a):
    _LOG.write(" ".join(map(str, a)) + "\n")
    _LOG.flush()


def main():
    log("start")
    Gui.showMainWindow()
    log("gui")
    doc = App.openDocument(SRC)
    Gui.ActiveDocument = Gui.getDocument(doc.Name)
    for o in doc.Objects:
        if o.TypeId == "Part::Feature" and o.ViewObject:
            c = color_for(o)
            o.ViewObject.ShapeColor = c
            o.ViewObject.LineColor = (0.08, 0.08, 0.08)
            o.ViewObject.LineWidth = 1.0
    log("colored")
    doc.save()
    log("saved")
    v = Gui.ActiveDocument.ActiveView
    try:
        v.setAnimationEnabled(False)
    except Exception:
        pass
    shots = [("iso", "viewIsometric", None), ("front", "viewFront", None), ("right", "viewRight", None), ("top", "viewTop", None),
             ("iso_rear", None, (-1, 1, 0.8)), ("iso_left", None, (1, 1, 0.7)), ("iso_low", None, (1, -0.8, 0.35))]
    for name, meth, d in shots:
        if meth:
            getattr(v, meth)()
        else:
            import pivy.coin as coin
            cam = v.getCameraNode()
            dv = App.Vector(*d)
            dv.normalize()
            rot = App.Rotation(App.Vector(0, 0, -1), App.Vector(0, 0, 1), -dv, "ZYX")
            r = App.Rotation(App.Vector(0, 0, 1), dv)
            # ustawienie kamery: patrzy wzdłuż -dv, góra = Z
            up = App.Vector(0, 0, 1)
            zc = dv
            xc = up.cross(zc)
            xc.normalize()
            yc = zc.cross(xc)
            m = App.Matrix(xc.x, yc.x, zc.x, 0, xc.y, yc.y, zc.y, 0, xc.z, yc.z, zc.z, 0, 0, 0, 0, 1)
            q = App.Rotation(m).Q
            cam.orientation.setValue(q[0], q[1], q[2], q[3])
        v.fitAll()
        Gui.updateGui()
        v.saveImage(os.path.join(OUT, "render_%s.png" % name), 1800, 1350, "#e9edf2")
        log("shot", name)
    print("RENDER OK", OUT)


try:
    main()
except Exception as ex:
    import traceback
    log("ERROR", ex, traceback.format_exc())
finally:
    os._exit(0)
