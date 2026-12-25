# KOMPAKT-7

Parametric CAD model of a tracked compactor robot, built from Python scripts in FreeCAD. The drawings come from the same geometry as the model, so a changed dimension shows up in both.

![Renders of the robot from four sides](final/KOMPAKT-7_rendery.png)

## What is in the repository

| Path | Contents |
|---|---|
| `design/params.py` | every design dimension, in millimetres |
| `cad/scripts/` | model, renders, drawings, sheet export and checks |
| `final/` | FreeCAD file, STEP, drawing sheets in PDF |
| `presentation/` | blueprints, exploded view and renders |

Open `final/KOMPAKT-7.step` in any CAD program, or start with the [A1 master sheet](final/KOMPAKT-7_MASTER_A1.pdf).

## Rebuild it

You need FreeCAD. On Linux use `./run.sh <script>`, on Windows `FreeCADCmd.exe <script>`, in this order:

1. `cad/scripts/build_model.py` writes the FreeCAD and STEP files
2. `cad/scripts/render_views.py` needs the FreeCAD window and writes the renders
3. `cad/scripts/make_drawings.py` projects the views and writes SVG sheets
4. `cad/scripts/export_sheets.py` runs in plain Python and exports PDF and PNG through headless Chrome or Edge
5. `cad/scripts/qa_check.py` checks the geometry, collisions, STEP export and sheet sizes

Collisions are allowed only for the contacts listed in `qa_check.py`.

## License

[MIT](LICENSE)
