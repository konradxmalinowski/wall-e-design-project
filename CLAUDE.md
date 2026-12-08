# KOMPAKT-7 Engineering

Parametryczny model CAD robota-kompaktora (FreeCAD, Part API) i blueprinty generowane z tej samej geometrii.

- Jedyne źródło wymiarów: `design/params.py`. Wymiary pochodne liczone w `cad/scripts/build_model.py`.
- Układ: X do przodu, Y w lewo, Z w górę, początek na osi symetrii na poziomie podłoża. Wymiary projektowe w mm.
- Kolejność uruchamiania (Windows: `FreeCADCmd.exe <skrypt>`, Linux: `./run.sh <skrypt>`):
  1. `cad/scripts/build_model.py` - FCStd + STEP
  2. `cad/scripts/render_views.py` (GUI FreeCAD, np. `xvfb-run freecad ...`) - kolory w FCStd + rendery
  3. `cad/scripts/make_drawings.py` - arkusze SVG (rzuty HLR przez `TechDraw.projectEx`)
  4. `cad/scripts/export_sheets.py` (zwykły Python) - PDF/PNG przez headless Edge/Chrome
  5. `cad/scripts/qa_check.py` - walidacja, kolizje, STEP, wymiary arkuszy, pliki
- Każda część to `Part::Feature` z właściwościami `Zespol`, `Typ`, `Ruchoma`. Zespoły to `App::Part`, w nich `*_Stale`, `*_Ruchome`, `*_Ogniwa`.
- Kolizje: zamierzone styki tylko na białej liście w `qa_check.py`.
- Lewa gąsienica i lewe ramię budowane jawnie, prawe to lustro względem XZ.
