# Contributing

Corrections to the drawings, new parts, better scripts and translations are welcome. For anything larger than a small fix, open an issue first.

By contributing you agree that your work is released under the [MIT License](LICENSE). Everyone taking part follows the [Code of Conduct](CODE_OF_CONDUCT.md).

## Set up

You need FreeCAD. The published model comes from the 2026.09.16 development build, and CI installs FreeCAD from conda-forge:

```bash
micromamba create -n cad -c conda-forge freecad
micromamba activate cad
export FREECADCMD=freecadcmd
```

`./run.sh <script>` then starts a script without the FreeCAD window. On Windows use `FreeCADCmd.exe <script>`.

## How the model is put together

- `design/params.py` is the only place for design dimensions. Values that follow from them are computed in `cad/scripts/build_model.py`.
- X points forward, Y to the left, Z up. The origin is on the symmetry plane at ground level. Units are millimetres.
- Every part is a `Part::Feature` with the properties `Zespol` (assembly), `Typ` (part name) and `Ruchoma` (moves or not). The parts table on the sheets is made from them.
- Build only the left track and the left arm. The right ones are mirrored.
- Part names, script messages and sheet labels are in Polish. If you do not speak Polish, write them in English and say so in the pull request.

## Before a pull request

```bash
./run.sh cad/scripts/build_model.py
./run.sh cad/scripts/qa_check.py
```

The last line has to end with `0 błędów` (0 errors). Read that line: FreeCAD does not return an error code when a check fails.

If two parts are meant to touch or overlap, add the pair to `WHITELIST` in `qa_check.py` with a reason.

If the shape changed, also run the renders and the drawings in the order given in the [README](README.md#build-it-yourself), then copy the new PDF, STEP and FreeCAD files to `final/`.

## Project page

The page is plain HTML and CSS in `site/`, English in `index.html` and Polish in `pl/index.html`. Change both. To see it with working downloads:

```bash
mkdir -p site/files && cp final/*.pdf final/*.step final/*.FCStd site/files/
python3 -m http.server --directory site
```
