# KOMPAKT-7

[![Checks](https://github.com/konradxmalinowski/wall-e-design-project/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/konradxmalinowski/wall-e-design-project/actions/workflows/ci.yml)

[Project page](https://konradxmalinowski.github.io/wall-e-design-project/), [Po polsku](README.pl.md)

CAD model of a tracked robot that collects rubbish and presses it into blocks. Python scripts build it in FreeCAD, and the drawings are projected from the same geometry, so a changed dimension shows up in both. It is a concept: nobody has built the robot.

![The robot and its exploded view](site/img/share.jpg)

## Renders

<table>
<tr>
<td width="33%" valign="top"><img src="site/img/iso.webp" alt="Front corner"><br>Front corner</td>
<td width="33%" valign="top"><img src="site/img/iso-left.webp" alt="Front left"><br>Front left</td>
<td width="33%" valign="top"><img src="site/img/iso-rear.webp" alt="Rear"><br>Rear</td>
</tr>
<tr>
<td width="33%" valign="top"><img src="site/img/front.webp" alt="Front"><br>Front</td>
<td width="33%" valign="top"><img src="site/img/side.webp" alt="Right side"><br>Right side</td>
<td width="33%" valign="top"><img src="site/img/top.webp" alt="Top"><br>Top</td>
</tr>
</table>

Full size: [`presentation/renders/`](presentation/renders)

## Drawings

Click a sheet to open the PDF. The labels are in Polish.

<table>
<tr>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_MASTER_A1.pdf"><img src="site/img/master.webp" alt="Whole robot, A1"></a><br><a href="final/KOMPAKT-7_MASTER_A1.pdf"><b>Whole robot, A1</b></a><br>Five views, isometric view, parts table</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_1_Glowica.pdf"><img src="site/img/head.webp" alt="Camera head, A3"></a><br><a href="final/KOMPAKT-7_A3_1_Glowica.pdf"><b>Camera head, A3</b></a><br>Mast and a section through one camera</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_2_Korpus.pdf"><img src="site/img/body.webp" alt="Body and press, A3"></a><br><a href="final/KOMPAKT-7_A3_2_Korpus.pdf"><b>Body and press, A3</b></a><br>Press chamber, hatch hinge at 1:1</td>
</tr>
<tr>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_3_Gasienica.pdf"><img src="site/img/track.webp" alt="Track, A3"></a><br><a href="final/KOMPAKT-7_A3_3_Gasienica.pdf"><b>Track, A3</b></a><br>46 links on each side, one link at 1:1</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A3_4_Ramie.pdf"><img src="site/img/arm.webp" alt="Arm, A3"></a><br><a href="final/KOMPAKT-7_A3_4_Ramie.pdf"><b>Arm, A3</b></a><br>Gripper, finger joint at 1:1</td>
<td width="33%" valign="top"><a href="final/KOMPAKT-7_A2_Rozstrzelony.pdf"><img src="site/img/exploded.webp" alt="Exploded view, A2"></a><br><a href="final/KOMPAKT-7_A2_Rozstrzelony.pdf"><b>Exploded view, A2</b></a><br>Assemblies pulled away from the body</td>
</tr>
</table>

SVG and PNG: [`presentation/blueprints/`](presentation/blueprints), [`presentation/exploded/`](presentation/exploded)

## In numbers

| | |
|---|---|
| Size | 844 x 572 x 911 mm |
| Model | 324 parts, 605 solids, 116 part types |
| Tracks | 46 links on each side, 24 mm pitch |
| Drawings | 6 sheets with 45 dimensions checked against the model |

There are no electronics, control software, strength calculations or tolerances.

## Files

| Path | Contents |
|---|---|
| [`final/KOMPAKT-7.step`](final/KOMPAKT-7.step) | model for any CAD program that reads STEP |
| [`final/KOMPAKT-7.FCStd`](final/KOMPAKT-7.FCStd) | FreeCAD model with colours and the parameter table |
| [`final/`](final) | the files above and the sheets in PDF |
| [`design/params.py`](design/params.py) | every design dimension, in millimetres and degrees |
| [`cad/scripts/`](cad/scripts) | model, renders, drawings, sheet export and checks |
| [`presentation/`](presentation) | drawings, exploded view and renders |
| [`site/`](site) | project page |

## Build it yourself

You need FreeCAD. On Linux:

```bash
git clone https://github.com/konradxmalinowski/wall-e-design-project.git
cd wall-e-design-project
export FREECADCMD=freecadcmd
./run.sh cad/scripts/build_model.py
./run.sh cad/scripts/qa_check.py
```

On Windows run `FreeCADCmd.exe <script>`. To make everything again, use this order:

1. `cad/scripts/build_model.py` writes the FreeCAD and STEP files
2. `cad/scripts/render_views.py` needs the FreeCAD window (`xvfb-run freecad` on a server) and writes the renders
3. `cad/scripts/make_drawings.py` projects the views and writes SVG sheets
4. `cad/scripts/export_sheets.py` runs in plain Python and exports PDF and PNG through headless Chrome or Edge
5. `cad/scripts/qa_check.py` checks the result

## What is checked

`qa_check.py` reads the finished files back and looks for:

- invalid or empty solids
- parts that share volume, apart from the cable contacts listed in the script
- a STEP file with a different number of solids or a different volume than the model
- dimensions on the sheets that do not match the model
- missing PDF or PNG sheets and PNG files with too low a resolution

GitHub Actions runs it on every push to `main`, once on the published files and once on a model rebuilt from the scripts.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Problems and ideas go to [issues](https://github.com/konradxmalinowski/wall-e-design-project/issues).

## Licence

Code, model and drawings: [MIT](LICENSE).

This is a fan project. The silhouette refers to the robot from the film WALL-E. It has no connection with Disney or Pixar and uses no material from the film.
