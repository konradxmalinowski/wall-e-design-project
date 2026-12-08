#!/bin/sh
# Uruchamia skrypt FreeCAD w trybie bez GUI (Linux). Na Windows: FreeCADCmd.exe cad\scripts\<skrypt>.py
export QT_QPA_PLATFORM=offscreen
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONIOENCODING=utf-8
exec ${FREECADCMD:-/opt/fc/bin/freecadcmd} "$@"
