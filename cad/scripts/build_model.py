"""KOMPAKT-7 - budowa parametrycznego modelu CAD (FreeCAD, tryb bez GUI).

Uruchomienie:  FreeCADCmd build_model.py
Wynik:         cad/source/KOMPAKT-7.FCStd, cad/exports/KOMPAKT-7.step
"""
import os
import sys
import math
import time

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.environ.get("K7_SCRIPTS", os.getcwd())
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "design"))
sys.path.insert(0, HERE)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from params import P, as_dict  # noqa: E402
from geom import (V, box, cbox, cylX, cylY, cylZ, tube, fuse, fillet, chamfer, is_parallel,  # noqa: E402
                  place, moved, rot_about, hex_prism, bolt_head, rivet, socket_screw, compound,
                  sweep_circle, helix_spring, hull2d, solid_of)

ASSEMBLIES = {
    "Korpus": "Korpus / prasa",
    "Glowica": "Głowica optyczna",
    "Ramie_L": "Ramię lewe",
    "Ramie_P": "Ramię prawe",
    "Gasienica_L": "Gąsienica lewa",
    "Gasienica_P": "Gąsienica prawa",
    "Detale": "Detale",
}

REG = []  # wpisy: dict(asm, grp, name, typ, shape)
_names = {}


def add(asm, grp, name, typ, shape):
    if shape is None:
        return
    n = _names.get(name, 0)
    _names[name] = n + 1
    if n:
        name = "%s_%03d" % (name, n)
    REG.append(dict(asm=asm, grp=grp, name=name, typ=typ, shape=shape))


def mirror_y(s):
    return s.mirror(V(0, 0, 0), V(0, 1, 0))


# ---------------------------------------------------------------------------
# KORPUS
# ---------------------------------------------------------------------------
def build_body():
    b = P.body
    x0, x1 = -b.L / 2, b.L / 2
    yw = b.W / 2
    z0, z1 = b.z0, b.z0 + b.H
    A = "Korpus"

    shell = box(x0, x1, -yw, yw, z0, z1)
    shell = fillet(shell, b.edge_r, lambda e: is_parallel(e, V(0, 0, 1)))
    shell = fillet(shell, b.top_edge_r, lambda e: abs(e.BoundBox.ZMin - z1) < 1e-6 and abs(e.BoundBox.ZMax - z1) < 1e-6)

    cuts = []
    g, gd = b.groove_w, b.groove_d
    flat_x = x1 - b.edge_r
    flat_y = yw - b.edge_r
    for s in (1, -1):
        ys = s * yw
        yo, yi = (ys - gd, ys + 1) if s > 0 else (ys - 1, ys + gd)
        for gx in (-70.0, 30.0):
            cuts.append(box(gx - g / 2, gx + g / 2, min(yo, yi), max(yo, yi), z0 + 12, z1 - 12))
        cuts.append(box(-flat_x, flat_x, min(yo, yi), max(yo, yi), 205 - g / 2, 205 + g / 2))
    for gy in (-150.0, 150.0):
        cuts.append(box(x1 - gd, x1 + 1, gy - g / 2, gy + g / 2, z0 + 14, z1 - 10))
    cuts.append(box(x1 - gd, x1 + 1, -flat_y, flat_y, 420 - g / 2, 420 + g / 2))
    for gy in (-130.0, 130.0):
        cuts.append(box(x0 - 1, x0 + gd, gy - g / 2, gy + g / 2, z0 + 14, z1 - 10))
    cuts.append(box(x0 - 1, x0 + gd, -flat_y, flat_y, 400 - g / 2, 400 + g / 2))
    for gy in (-70.0, 70.0):
        cuts.append(box(-flat_x, flat_x, gy - g / 2, gy + g / 2, z1 - gd, z1 + 1))

    # komora prasy
    cz0 = z0 + b.chamber_z
    cz1 = cz0 + b.chamber_h
    cxb = x1 - b.chamber_depth
    cw = b.chamber_w / 2
    cuts.append(box(cxb, x1 + 1, -cw, cw, cz0, cz1))
    # wnęka serwisowa za kratką (lewy bok)
    cuts.append(box(-126, 6, yw - 30, yw + 1, 224, 326))
    # szczeliny wentylacyjne z tyłu
    for k in range(6):
        zz = 335 + 9 * k
        cuts.append(box(x0 - 1, x0 + 3, -90, 90, zz, zz + 5))
    # wgniecenia eksploatacyjne
    for (cx, cy, cz, R, d) in [(-120, yw, 150, 45, 1.3), (150, -yw, 300, 40, 1.0), (-30, -yw, 120, 50, 1.4),
                               (x1, 165, 120, 30, 1.0), (x0, -150, 160, 35, 1.1)]:
        if abs(cy) == yw:
            c = V(cx, cy + math.copysign(R - d, cy), cz)
        else:
            c = V(cx + math.copysign(R - d, cx), cy, cz)
        cuts.append(Part.makeSphere(R, c))
    shell = solid_of(shell.cut(cuts))
    add(A, "Stale", "Korpus_skrzynia", "Skrzynia korpusu", shell)

    # --- wnętrze komory prasy (widoczna konstrukcja wewnętrzna) ---
    add(A, "Stale", "Komora_plyta_scierna", "Płyta ścierna komory", box(cxb + 2, x1 - 2, -cw + 15, cw - 15, cz0, cz0 + 4))
    rods = []
    for ry in (-cw + 25, cw - 25):
        for rz in (cz0 + 25, cz1 - 25):
            rods.append(cylX(7, cxb, x1 - 4, ry, rz))
    add(A, "Stale", "Prowadnice_prasy", "Prowadnica płyty prasy", compound(rods))
    add(A, "Stale", "Dlawnica_silownika", "Dławnica siłownika prasy", tube(32, 22.5, 8, V(cxb, 0, (cz0 + cz1) / 2), V(1, 0, 0)))
    ram_x1 = cxb + b.ram_x
    ram_x0 = ram_x1 - b.ram_t
    ram = box(ram_x0, ram_x1, -cw + 7, cw - 7, cz0 + 7, cz1 - 7)
    ribs = [box(ram_x1 - 0.01, ram_x1 + 6, -cw + 15, cw - 15, zz - 5, zz + 5) for zz in (cz0 + 45, (cz0 + cz1) / 2, cz1 - 45)]
    ram = fuse([ram] + ribs)
    ram = solid_of(ram.cut([cylX(7.5, ram_x0 - 1, ram_x1 + 7, r.BoundBox.Center.y, r.BoundBox.Center.z) for r in rods]))
    add(A, "Ruchome", "Plyta_prasy", "Płyta dociskowa prasy", ram)
    add(A, "Ruchome", "Tloczysko_prasy", "Tłoczysko siłownika prasy", cylX(22, cxb + 8, ram_x0, 0, (cz0 + cz1) / 2))

    # --- przednia klapa komory na zawiasach ---
    hx, hz = x1 + 10, z0 + 32       # oś zawiasu
    ov = b.hatch_overlap
    hy = cw + ov
    hatch = box(x1 + 0.5, x1 + 0.5 + b.hatch_t, -hy, hy, z0 + 42, cz1 + ov)
    hatch = fillet(hatch, 4, lambda e: is_parallel(e, V(1, 0, 0)))
    hribs = []
    for ry in (-70, 0, 70):
        r = box(x1 + 0.5 + b.hatch_t - 0.01, x1 + 0.5 + b.hatch_t + 4, ry - 7, ry + 7, z0 + 70, cz1 - 15)
        hribs.append(fillet(r, 2.5, lambda e: abs(e.BoundBox.XMin - (x1 + 0.5 + b.hatch_t + 4)) < 1e-6))
    hparts = [hatch] + hribs
    segs = [(-hy + i * (2 * hy / 5), -hy + (i + 1) * (2 * hy / 5)) for i in range(5)]
    fixed_kn = []
    for i, (ya, yb) in enumerate(segs):
        ya, yb = ya + 0.5, yb - 0.5
        if i % 2 == 0:
            kn = fuse([cylY(7, ya, yb, hx, hz), box(x1, x1 + 12, ya, yb, hz - 14, hz - 2)])
            fixed_kn.append(kn)
        else:
            hparts += [cylY(7, ya, yb, hx, hz), box(hx - 5, hx + 5, ya, yb, hz, z0 + 42.5)]
    pin = fuse([cylY(3.5, -hy - 3, hy + 3, hx, hz), cylY(6, -hy - 6, -hy - 3, hx, hz), cylY(6, hy + 3, hy + 6, hx, hz)])
    hatch = solid_of(fuse(hparts).cut(cylY(3.5, -hy - 10, hy + 10, hx, hz)))
    fixed_kn = [solid_of(k.cut(cylY(3.5, -hy - 10, hy + 10, hx, hz))) for k in fixed_kn]
    add(A, "Stale", "Zawias_klapy_staly", "Zawias klapy - część stała", compound(fixed_kn))
    add(A, "Stale", "Sworzen_zawiasu_klapy", "Sworzeń zawiasu", pin)
    hface = x1 + 0.5 + b.hatch_t
    handle = fuse([cylX(5, hface, hface + 16, -45, cz1 - 5), cylX(5, hface, hface + 16, 45, cz1 - 5),
                   cylY(5, -45, 45, hface + 16, cz1 - 5), Part.makeSphere(5, V(hface + 16, -45, cz1 - 5)),
                   Part.makeSphere(5, V(hface + 16, 45, cz1 - 5))])
    hriv = []
    for zz in range(int(z0 + 50), int(cz1 - 12), 36):
        for yy in (-hy + 7, hy - 7):
            hriv.append(place(rivet(), V(hface, yy, zz), V(1, 0, 0)))
    for yy in range(-100, 101, 40):
        hriv.append(place(rivet(), V(hface, yy, cz1 + ov - 7), V(1, 0, 0)))
    tongue = [box(hface, hface + 5, s * (cw + 3) - 6, s * (cw + 3) + 6, cz1 - 2, cz1 + 10) for s in (1, -1)]
    hatch = fuse([hatch] + tongue)
    ang = b.hatch_open_deg
    piv = V(hx, 0, hz)
    add(A, "Ruchome", "Klapa_prasy", "Klapa komory prasy", rot_about(hatch, piv, V(0, 1, 0), ang))
    add(A, "Ruchome", "Uchwyt_klapy", "Uchwyt klapy", rot_about(handle, piv, V(0, 1, 0), ang))
    add(A, "Ruchome", "Nity_klapy", "Nit", rot_about(compound(hriv), piv, V(0, 1, 0), ang))
    latches = [fillet(box(x1, x1 + 10, s * (cw + 16) - 6, s * (cw + 16) + 6, cz1 - 6, cz1 + 14), 1.5) for s in (1, -1)]
    add(A, "Stale", "Zaczepy_klapy", "Zaczep klapy", compound(latches))

    # --- wskaźnik naładowania ---
    bez = box(x1, x1 + 5, -110, -30, 365, 395)
    bez = fillet(bez, 2, lambda e: is_parallel(e, V(1, 0, 0)))
    bez = solid_of(bez.cut(box(x1 - 1, x1 + 6, -104, -36, 371, 389)))
    add(A, "Stale", "Wskaznik_ramka", "Ramka wskaźnika naładowania", bez)
    n = b.batt_segments
    sw = (68 - (n + 1) * 1.5) / n
    segs_b = [box(x1, x1 + 2.5, -104 + 1.5 + k * (sw + 1.5), -104 + 1.5 + k * (sw + 1.5) + sw, 373, 387) for k in range(n)]
    add(A, "Stale", "Wskaznik_segmenty", "Segment wskaźnika", compound(segs_b))

    # --- tylna klapa serwisowa z zawiasami ---
    rh0, rh1 = 150.0, 150.0 + b.rear_hatch_h
    rw = b.rear_hatch_w / 2
    rhatch = box(x0 - b.rear_hatch_t, x0, -rw, rw, rh0, rh1)
    rhatch = fillet(rhatch, 5, lambda e: is_parallel(e, V(1, 0, 0)))
    rparts = [rhatch]
    rfixed = []
    ax, ay = x0 - 6, -rw - 6
    for (za, zb) in ((160, 200), (270, 310)):
        thirds = [(za, za + 13), (za + 13.5, zb - 13.5), (zb - 13, zb)]
        for k, (qa, qb) in enumerate(thirds):
            if k == 1:
                rparts += [cylZ(5, qa, qb, ax, ay), box(ax - 2, ax + 2, ay, -rw + 0.5, qa, qb)]
            else:
                rfixed.append(fuse([cylZ(5, qa, qb, ax, ay), box(x0 - 4, x0, ay - 14, ay, qa, qb)]))
    rpin = compound([fuse([cylZ(2.5, za - 2, zb + 2, ax, ay), cylZ(4, zb + 2, zb + 4, ax, ay)]) for (za, zb) in ((160, 200), (270, 310))])
    rhatch = fuse(rparts)
    rhatch = solid_of(rhatch.cut([cylZ(2.5, 150, 330, ax, ay)]))
    rfixed = [solid_of(f.cut(cylZ(2.5, 150, 330, ax, ay))) for f in rfixed]
    tongue = box(x0 - 12, x0 - 6, rw - 6, rw - 0.5 + 4, 230, 242)
    rhatch = fuse([rhatch, tongue])
    rhandle = fuse([cylX(4.5, x0 - 20, x0 - 6, 70, 205), cylX(4.5, x0 - 20, x0 - 6, 70, 265), cylZ(4.5, 205, 265, x0 - 20, 70),
                    Part.makeSphere(4.5, V(x0 - 20, 70, 205)), Part.makeSphere(4.5, V(x0 - 20, 70, 265))])
    add(A, "Ruchome", "Klapa_tylna", "Tylna klapa serwisowa", rhatch)
    add(A, "Ruchome", "Uchwyt_klapy_tylnej", "Uchwyt klapy", rhandle)
    add(A, "Stale", "Zawias_klapy_tylnej_staly", "Zawias klapy - część stała", compound(rfixed))
    add(A, "Stale", "Sworzen_zawiasu_tylnego", "Sworzeń zawiasu", rpin)
    add(A, "Stale", "Zamek_klapy_tylnej", "Zaczep klapy", fillet(box(x0 - 14, x0, rw + 4, rw + 18, 226, 246), 1.5))
    rriv = [place(rivet(5, 1.5), V(x0 - b.rear_hatch_t, yy, zz), V(-1, 0, 0)) for yy in (-rw + 10, rw - 10) for zz in range(int(rh0 + 12), int(rh1 - 5), 30)]
    add(A, "Ruchome", "Nity_klapy_tylnej", "Nit", compound(rriv))

    # --- lewy bok: panel serwisowy z kratką + konstrukcja wewnętrzna ---
    fr = box(-130, 10, yw, yw + 4, 220, 330)
    fr = fillet(fr, 4, lambda e: is_parallel(e, V(0, 1, 0)))
    fr = solid_of(fr.cut(box(-120, 0, yw - 1, yw + 5, 230, 320)))
    add(A, "Stale", "Panel_serwisowy", "Panel serwisowy", fr)
    slats = []
    nsl = b.vent_slats
    for k in range(nsl):
        zc = 235.5 + k * (79.0 / (nsl - 1))
        sl = cbox(-60, 0, 0, 120, 2.0, 10)
        sl = rot_about(sl, V(0, 0, 0), V(1, 0, 0), 35)
        sl.translate(V(0, yw - 2, zc))
        slats.append(sl)
    add(A, "Stale", "Kratka_wentylacyjna", "Lamela kratki wentylacyjnej", compound(slats))
    inner = [box(-118, -2, yw - 30, yw - 27, 228, 322)]  # ściana działowa
    col = fuse([box(-70, -56, yw - 27, yw - 24, 226, 324), box(-70, -67, yw - 24, yw - 14, 226, 324), box(-59, -56, yw - 24, yw - 14, 226, 324)])
    pack = fillet(box(-114, -76, yw - 27, yw - 9, 232, 300), 2)
    pack2 = fillet(box(-50, -6, yw - 27, yw - 9, 232, 300), 2)
    add(A, "Stale", "Sciana_dzialowa", "Ściana działowa", inner[0])
    add(A, "Stale", "Slupek_wewnetrzny", "Słupek konstrukcji wewnętrznej", col)
    add(A, "Stale", "Moduly_baterii", "Moduł baterii", compound([pack, pack2]))
    pb = [place(bolt_head(7, 3), V(px, yw + 4, pz), V(0, 1, 0)) for px in (-124, 4, -60) for pz in (225, 325)]
    add(A, "Stale", "Sruby_panelu", "Śruba M5", compound(pb))

    # --- prawy bok: skrzynka przyłączeniowa, tabliczka, przewód ---
    jb = fillet(box(-40, 40, -yw - 20, -yw, 250, 310), 4)
    gl0 = cylX(7, 40, 48, -yw - 11, 295)
    lid = fillet(box(-36, 36, -yw - 23, -yw - 20, 254, 306), 2)
    add(A, "Stale", "Skrzynka_przylaczeniowa", "Skrzynka przyłączeniowa", jb)
    add(A, "Stale", "Pokrywa_skrzynki", "Pokrywa skrzynki", lid)
    add(A, "Stale", "Wkrety_pokrywy", "Wkręt M4", compound([place(socket_screw(5, 3), V(px, -yw - 23, pz), V(0, -1, 0)) for px in (-30, 30) for pz in (260, 300)]))
    gl = cylZ(7, 322, 330, 70, -yw - 11)
    add(A, "Stale", "Dlawiki_przewodu", "Dławik przewodu", compound([gl0, gl]))
    cab, _ = sweep_circle([V(48.2, -yw - 11, 295), V(60, -yw - 11, 299), V(68, -yw - 11, 310), V(70, -yw - 11, 321.8)], 4.5)
    add(A, "Stale", "Przewod_zasilania_ramienia", "Przewód zasilający", cab)
    plate = box(-120, -60, -yw - 2, -yw, 380, 420)
    add(A, "Stale", "Tabliczka_znamionowa", "Tabliczka znamionowa", plate)
    add(A, "Stale", "Nity_tabliczki", "Nit", compound([place(rivet(4, 1.2), V(px, -yw - 2, pz), V(0, -1, 0)) for px in (-115, -65) for pz in (385, 415)]))

    # --- wzmocnienia narożników, płyty ochronne ---
    cps = []
    criv = []
    for s in (1, -1):
        for (xa, xb) in ((flat_x - b.corner_plate_w, flat_x), (-flat_x, -flat_x + b.corner_plate_w)):
            y_in, y_out = s * yw, s * (yw + b.corner_plate_t)
            cps.append(fillet(box(xa, xb, min(y_in, y_out), max(y_in, y_out), 200, 440), 3, lambda e: is_parallel(e, V(0, 1, 0))))
            for zz in range(215, 440, 30):
                criv.append(place(rivet(), V((xa + xb) / 2, y_out, zz), V(0, s, 0)))
    add(A, "Stale", "Wzmocnienia_naroznikow", "Wzmocnienie narożnika", compound(cps))
    add(A, "Stale", "Nity_wzmocnien", "Nit", compound(criv))
    sk = []
    skb = []
    for s in (1, -1):
        y_in, y_out = s * yw, s * (yw + b.skirt_t)
        sk.append(chamfer(box(-130, 130, min(y_in, y_out), max(y_in, y_out), 140, 185), 3, lambda e: is_parallel(e, V(1, 0, 0))))
        for px in (-115, -40, 40, 115):
            skb.append(place(bolt_head(), V(px, y_out, 162), V(0, s, 0)))
    add(A, "Stale", "Plyty_ochronne_boczne", "Płyta ochronna boczna", compound(sk))
    add(A, "Stale", "Sruby_plyt_ochronnych", "Śruba M6", compound(skb))
    bump = chamfer(box(x1, x1 + 8, -150, 150, 72, 86), 2, lambda e: is_parallel(e, V(0, 1, 0)))
    add(A, "Stale", "Zderzak_przedni", "Zderzak przedni", bump)
    add(A, "Stale", "Sruby_zderzaka", "Śruba M6", compound([place(bolt_head(8, 3.5), V(x1 + 8, py, 79), V(1, 0, 0)) for py in (-130, -65, 0, 65, 130)]))
    add(A, "Stale", "Plyta_podwozia", "Płyta podwozia", box(-180, 180, -150, 150, z0 - 4, z0))

    # --- gniazda montażowe masztu i ramion ---
    add(A, "Stale", "Gniazdo_masztu", "Gniazdo masztu", cylZ(66, z1, z1 + 4, -60, 0))
    a = P.arm
    sock = []
    sb = []
    for s in (1, -1):
        y_in, y_out = s * yw, s * (yw + 6)
        sock.append(fillet(box(a.shoulder_x - 40, a.shoulder_x + 40, min(y_in, y_out), max(y_in, y_out), a.shoulder_z - 45, a.shoulder_z + 45), 6, lambda e: is_parallel(e, V(0, 1, 0))))
    add(A, "Stale", "Gniazda_ramion", "Gniazdo ramienia", compound(sock))

    # pokrywa górna
    tc = box(12, 120, -60, 60, z1, z1 + 3)
    tc = fillet(tc, 6, lambda e: is_parallel(e, V(0, 0, 1)))
    add(A, "Stale", "Pokrywa_gorna", "Pokrywa górna", tc)
    add(A, "Stale", "Sruby_pokrywy_gornej", "Śruba M5", compound([place(bolt_head(7, 3), V(px, py, z1 + 3), V(0, 0, 1)) for px in (20, 66, 112) for py in (-52, 52)]))


# ---------------------------------------------------------------------------
# GĄSIENICE
# ---------------------------------------------------------------------------
def track_path():
    t = P.track
    off = t.clearance + t.link_t / 2
    zc_road = t.grouser_h + t.link_t / 2 + t.road_rc + off
    ztop_s = t.sprocket_z + t.sprocket_rc + off
    ztop_i = t.idler_z + t.idler_rc + off
    circles = [(t.sprocket_x, t.sprocket_z, t.sprocket_rc), (t.idler_x, t.idler_z, t.idler_rc)]
    circles += [(x, zc_road, t.road_rc) for x in t.road_x]
    rollers = []
    for x in t.roller_x:
        ztop = ztop_s + (ztop_i - ztop_s) * (x - t.sprocket_x) / (t.idler_x - t.sprocket_x)
        zr = ztop - (t.roller_rc + off) + 1.5
        rollers.append((x, zr))
        circles.append((x, zr, t.roller_rc))
    pts = []
    for (cx, cz, rc) in circles:
        R = rc + off
        for i in range(720):
            a = 2 * math.pi * i / 720
            pts.append((round(cx + R * math.cos(a), 6), round(cz + R * math.sin(a), 6)))
    H = hull2d(pts)
    return H, zc_road, rollers


def walk_links(H, pitch_target):
    """Rozmieszcza sworznie co podziałkę p (cięciwa) po zamkniętej ścieżce; p dobierane bisekcją,
    aby N-ty sworzeń trafił dokładnie w punkt startowy."""
    n = len(H)
    seg = [(H[i], H[(i + 1) % n]) for i in range(n)]
    total = sum(math.hypot(b2[0] - a[0], b2[1] - a[1]) for a, b2 in seg)
    zmin = min(h[1] for h in H)
    i0 = min((i for i in range(n) if H[i][1] < zmin + 1e-6), key=lambda i: abs(H[i][0]))
    count = max(30, round(total / pitch_target))

    def run(p):
        q, si, pts, prog = H[i0], i0, [H[i0]], 0.0
        for _ in range(count):
            for k in range(n):
                j = (si + k) % n
                a, b2 = seg[j]
                dx, dz = b2[0] - a[0], b2[1] - a[1]
                fx, fz = a[0] - q[0], a[1] - q[1]
                A = dx * dx + dz * dz
                B = 2 * (fx * dx + fz * dz)
                C = fx * fx + fz * fz - p * p
                disc = B * B - 4 * A * C
                if disc < 0:
                    continue
                tt = (-B + math.sqrt(disc)) / (2 * A)
                if 0 <= tt <= 1:
                    q = (a[0] + tt * dx, a[1] + tt * dz)
                    prog += ((j - si) % n)
                    si = j
                    pts.append(q)
                    break
            else:
                raise RuntimeError("walk failed")
        return pts, prog

    def closure(p):
        pts, prog = run(p)
        q = pts[-1]
        d = math.hypot(q[0] - pts[0][0], q[1] - pts[0][1])
        # gdy obeszliśmy cały obwód (prog >= n) - przeskok; inaczej niedobór
        sgn = 1 if prog >= n else -1
        return sgn * d, pts

    lo, hi = total / count * 0.97, total / count * 1.03
    for _ in range(60):
        mid = (lo + hi) / 2
        fm, _ = closure(mid)
        if fm > 0:
            hi = mid
        else:
            lo = mid
    p = (lo + hi) / 2
    f, pts = closure(p)
    return p, pts[:-1], total, abs(f)


def make_link(p):
    t = P.track
    hw = t.width / 2
    th = t.link_t / 2
    r = t.pin_r
    g = 4.5
    parts = [box(g, p - g, -hw, hw, -th, th)]
    # język i ucho przegubu A (zewnętrzne) przy x=0, B (środkowe) przy x=p
    for (ya, yb) in ((31, hw), (-hw, -31)):
        parts += [box(0, g + 0.01, ya, yb, -th, th), cylY(r, ya, yb, 0, 0)]
    parts += [box(p - g - 0.01, p, -30, 30, -th, th), cylY(r, -30, 30, p, 0)]
    # ostroga na zewnątrz (-z)
    gr = box(p / 2 - 3.5, p / 2 + 3.5, -hw + 1, hw - 1, -th - t.grouser_h, -th + 0.01)
    gr = chamfer(gr, 1.5, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.ZMax < -th - t.grouser_h + 1e-6)
    parts.append(gr)
    # ząb prowadzący (wewnątrz, +z)
    hn = box(p / 2 - t.horn_l / 2, p / 2 + t.horn_l / 2, -t.horn_w / 2, t.horn_w / 2, th - 0.01, th + t.horn_h)
    hn = chamfer(hn, 3.0, lambda e: e.BoundBox.ZMin > th + t.horn_h - 1e-6)
    parts.append(hn)
    # kapsle sworznia
    parts += [cylY(2.8, hw, hw + 2, 0, 0), cylY(2.8, -hw - 2, -hw, 0, 0)]
    lk = fuse(parts)
    # przetłoczenia płyty (kieszenie na stronie wewnętrznej)
    pk = [box(g + 2.5, p - g - 2.5, ya, yb, th - 1.2, th + 1) for (ya, yb) in ((14, 26), (-26, -14))]
    lk = solid_of(lk.cut(pk))
    return lk


def build_track(side_name):
    t = P.track
    A = "Gasienica_L"
    yc = t.y_center
    H, zc_road, rollers = track_path()
    p, pins, perim, err = walk_links(H, t.pitch_target)
    link = make_link(p)
    links = []
    for i in range(len(pins)):
        a, b2 = pins[i], pins[(i + 1) % len(pins)]
        dx, dz = (b2[0] - a[0]) / p, (b2[1] - a[1]) / p
        m = App.Matrix(dx, 0, -dz, a[0],
                       0, 1, 0, yc,
                       dz, 0, dx, a[1],
                       0, 0, 0, 1)
        s = link.copy()
        s.transformShape(m)
        links.append(s)
    for i, s in enumerate(links):
        add(A, "Ogniwa", "Ogniwo_%02d" % (i + 1), "Ogniwo gąsienicy", s)

    hg = t.wheel_gap / 2
    off = t.clearance + t.link_t / 2

    def r_eff(rc):
        # cięciwa ogniwa wchodzi do wnętrza łuku o strzałkę p^2/8R - koło zmniejszone o tę wartość
        return rc - p * p / (8 * (rc + off)) - 0.3
    # --- rama trapezowa (z offsetu ścieżki) ---
    poly = [V(x, 0, z) for (x, z) in H] + [V(H[0][0], 0, H[0][1])]
    face = Part.Face(Part.makePolygon(poly))
    d_in = t.link_t / 2 + t.horn_h + 3
    fo = face.makeOffset2D(-d_in, 2)
    clip = box(-150, 160, -1, 1, 34, 400)
    fo = fo.common(clip)
    frame = fo.extrude(V(0, t.frame_t, 0))
    frame.translate(V(0, yc - t.frame_t / 2, 0))
    frame = solid_of(frame)
    bosses = []
    axles_road = []
    for x in t.road_x:
        bosses += [cylY(16, yc - 14, yc - t.frame_t / 2 + 0.01, x, zc_road), cylY(16, yc + t.frame_t / 2 - 0.01, yc + 14, x, zc_road)]
    for (x, zr) in rollers:
        bosses += [cylY(12, yc - 14, yc - t.frame_t / 2 + 0.01, x, zr), cylY(12, yc + t.frame_t / 2 - 0.01, yc + 14, x, zr)]
    frame = fuse([frame] + bosses)
    holes = [cylY(18, yc - 20, yc + 20, xx, 100) for xx in (-40, 40)]
    holes += [cylY(t.axle_r, yc - 50, yc + 50, x, zc_road) for x in t.road_x]
    holes += [cylY(6, yc - 50, yc + 50, x, zr) for (x, zr) in rollers]
    frame = solid_of(frame.cut(holes))
    add(A, "Stale", "Rama_gasienicy", "Rama trapezowa gąsienicy", frame)

    def disk(rc, w, ya, bore, nholes, rh, hole_r):
        d = cylY(rc, ya, ya + w, 0, 0)
        d = fillet(d, min(3, w / 4), lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - rc) < 1e-6)
        cuts = [cylY(bore, ya - 1, ya + w + 1, 0, 0)]
        for k in range(nholes):
            a = 2 * math.pi * k / nholes
            cuts.append(cylY(hole_r, ya - 1, ya + w + 1, rh * math.cos(a), rh * math.sin(a)))
        return solid_of(d.cut(cuts))

    # --- koła podporowe ×4 ---
    w = t.wheel_w
    for i, x in enumerate(t.road_x):
        dl = []
        for ya in (yc - hg - w, yc + hg):
            dd = disk(r_eff(t.road_rc), w, ya, t.axle_r, 6, 21, 5)
            dd.translate(V(x, 0, zc_road))
            dl.append(dd)
        add(A, "Ruchome", "Kolo_podporowe_%d" % (i + 1), "Koło podporowe (para tarcz)", compound(dl))
        add(A, "Ruchome", "Os_kola_podporowego_%d" % (i + 1), "Oś koła podporowego", cylY(t.axle_r, yc - hg - w, yc + hg + w, x, zc_road))
        cap = cylY(14, yc + hg + w, yc + hg + w + 5, x, zc_road)
        add(A, "Ruchome", "Piasta_kola_podporowego_%d" % (i + 1), "Kołpak piasty", fillet(cap, 1.5, lambda e: e.BoundBox.YMin > yc + hg + w + 4))
        bl = []
        for k in range(5):
            a = 2 * math.pi * (k + 0.5) / 6
            bl.append(place(bolt_head(6, 3), V(x + 19 * math.cos(a), yc + hg + w, zc_road + 19 * math.sin(a)), V(0, 1, 0)))
        add(A, "Ruchome", "Sruby_kola_podporowego_%d" % (i + 1), "Śruba piasty M4", compound(bl))

    # --- rolki górne ×2 ---
    for i, (x, zr) in enumerate(rollers):
        dl = []
        for ya in (yc - hg - 14, yc + hg):
            dd = disk(r_eff(t.roller_rc), 14, ya, 6, 0, 0, 0)
            dd.translate(V(x, 0, zr))
            dl.append(dd)
        add(A, "Ruchome", "Rolka_gorna_%d" % (i + 1), "Rolka górna (para)", compound(dl))
        add(A, "Ruchome", "Os_rolki_%d" % (i + 1), "Oś rolki górnej", fuse([cylY(6, yc - hg - 14, yc + hg + 14, x, zr), cylY(8, yc + hg + 14, yc + hg + 18, x, zr)]))

    # --- koło napędowe z zębami ---
    sx, sz = t.sprocket_x, t.sprocket_z
    sp_parts = []
    nt = t.sprocket_teeth
    for ya in (yc - hg - 12, yc + hg):
        d = cylY(42, ya, ya + 12, 0, 0)
        teeth = []
        for k in range(nt):
            a = 2 * math.pi * k / nt
            prof = [V(-7, 0, 40), V(7, 0, 40), V(3.5, 0, r_eff(t.sprocket_rc)), V(-3.5, 0, r_eff(t.sprocket_rc)), V(-7, 0, 40)]
            tf = Part.Face(Part.makePolygon(prof)).extrude(V(0, 12, 0))
            tf.translate(V(0, ya, 0))
            teeth.append(rot_about(tf, V(0, 0, 0), V(0, 1, 0), math.degrees(a)))
        d = fuse([d] + teeth)
        d = solid_of(d.cut([cylY(6, ya - 1, ya + 13, 30 * math.cos(2 * math.pi * k / 6 + 0.3), 30 * math.sin(2 * math.pi * k / 6 + 0.3)) for k in range(6)]))
        sp_parts.append(d)
    sp_parts += [cylY(22, yc + hg + 12 - 0.01, yc + hg + 20, 0, 0), cylY(22, yc - hg - 20, yc - hg - 12 + 0.01, 0, 0)]
    sp = compound([solid_of(s.cut(cylY(12, yc - 80, yc + 80, 0, 0))) for s in [fuse(sp_parts)]])
    sp = moved(sp, App.Placement(V(sx, 0, sz), App.Rotation()))
    add(A, "Ruchome", "Kolo_napedowe", "Koło napędowe z zębami", sp.Solids[0] if len(sp.Solids) == 1 else sp)
    add(A, "Ruchome", "Wal_napedowy", "Wał napędowy", fuse([cylY(12, P.body.W / 2 + 21.5, yc + hg + 20, sx, sz), cylY(9, yc + hg + 20, yc + hg + 25, sx, sz)]))
    add(A, "Ruchome", "Sruby_piasty_napedowej", "Śruba piasty M4", compound([place(bolt_head(6, 3), V(sx + 15.5 * math.cos(2 * math.pi * k / 6), yc + hg + 20, sz + 15.5 * math.sin(2 * math.pi * k / 6)), V(0, 1, 0)) for k in range(6)]))
    yw = P.body.W / 2
    mh = fuse([cylY(34, yw, yw + 21, sx, sz), cylY(42, yw, yw + 6, sx, sz)])
    mh = fillet(mh, 2, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - 34) < 1e-6 and e.BoundBox.YMin > yw + 20)
    add(A, "Stale", "Obudowa_przekladni", "Obudowa przekładni napędowej", mh)
    add(A, "Stale", "Sruby_przekladni", "Śruba M5", compound([place(bolt_head(5, 3), V(sx + 38 * math.cos(2 * math.pi * k / 8), yw + 6, sz + 38 * math.sin(2 * math.pi * k / 8)), V(0, 1, 0)) for k in range(8)]))

    # --- koło napinające ---
    ix, iz = t.idler_x, t.idler_z
    idl = []
    for ya in (yc - hg - 12, yc + hg):
        dd = disk(r_eff(t.idler_rc), 12, ya, t.axle_r, 5, 28, 6)
        idl.append(dd)
    idl += [cylY(16, yc + hg + 12 - 0.01, yc + hg + 18, 0, 0), cylY(16, yc - hg - 18, yc - hg - 12 + 0.01, 0, 0)]
    idf = solid_of(fuse(idl).cut(cylY(t.axle_r, yc - 80, yc + 80, 0, 0)))
    idf.translate(V(ix, 0, iz))
    add(A, "Ruchome", "Kolo_napinajace", "Koło napinające", idf)
    add(A, "Ruchome", "Os_kola_napinajacego", "Oś koła napinającego", cylY(t.axle_r, yc - hg - 18, yc + hg + 18, ix, iz))
    rod = fuse([cylX(5, 160, ix - t.axle_r, yc, iz), moved(hex_prism(14, 6), App.Placement(V(162, yc, iz), App.Rotation(V(0, 1, 0), 90)))])
    add(A, "Stale", "Napinacz_sruba", "Śruba napinacza", rod)

    # --- wsporniki do korpusu i błotnik ---
    yin = yc - t.frame_t / 2
    br = []
    brb = []
    for xa in (-110, 70):
        br.append(fillet(box(xa, xa + 40, yw, yin, 95, 130), 3, lambda e: is_parallel(e, V(0, 1, 0))))
        for xb in (xa + 10, xa + 30):
            brb.append(place(bolt_head(), V(xb, (yw + yin) / 2, 130), V(0, 0, 1)))
    add(A, "Stale", "Wsporniki_gasienicy", "Wspornik mocowania gąsienicy", compound(br))
    add(A, "Stale", "Sruby_wspornikow", "Śruba M6", compound(brb))
    fen = fuse([box(-240, 232, yw + 0.5, yc + 54, 190, 194), box(-240, 232, yc + 50, yc + 54, 162, 190.01)])
    fen = fillet(fen, 3, lambda e: is_parallel(e, V(1, 0, 0)) and e.BoundBox.YMax > yc + 53)
    add(A, "Stale", "Blotnik_oslona", "Błotnik / osłona boczna", fen)
    gus = [box(gx - 4, gx + 4, yw + 5, yw + 8.5, 170, 190) for gx in (-100, 0, 100)]
    add(A, "Stale", "Zebra_blotnika", "Żebro błotnika", compound(gus))
    add(A, "Stale", "Sruby_blotnika", "Śruba M6", compound([place(bolt_head(8, 3.5), V(fx, yc + 30, 194), V(0, 0, 1)) for fx in (-210, -120, -30, 60, 150, 215)]))
    return dict(pitch=p, n=len(pins), perim=perim, closure=err, zc_road=zc_road, rollers=rollers)


# ---------------------------------------------------------------------------
# RAMIĘ
# ---------------------------------------------------------------------------
def stadium(p0, p1, h, ya, yb):
    """Ogniwo palca: stadion w płaszczyźnie XZ od p0 do p1, grubość 2h, szerokość ya..yb."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    a = math.degrees(math.atan2(dz, dx))
    s = fuse([box(0, L, ya, yb, -h, h), cylY(h, ya, yb, 0, 0), cylY(h, ya, yb, L, 0)])
    return moved(s, App.Placement(V(p0[0], 0, p0[1]), App.Rotation(V(0, 1, 0), -a)))


def seg_part(p0, p1, h, ya, yb, s0, s1):
    """Fragment stadionu między odległościami s0..s1 wzdłuż osi (bez zaokrągleń na cięciach)."""
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    a = math.degrees(math.atan2(dz, dx))
    full = fuse([box(0, L, ya, yb, -h, h), cylY(h, ya, yb, 0, 0), cylY(h, ya, yb, L, 0)])
    full = solid_of(full.common(box(s0, s1, ya - 1, yb + 1, -h - 1, h + 1)))
    return moved(full, App.Placement(V(p0[0], 0, p0[1]), App.Rotation(V(0, 1, 0), -a)))


def build_finger(a):
    """Palec w lokalnym układzie: oś X wzdłuż ramienia, Z promieniowo (palec górny)."""
    B = (424.0, 24.0)
    a1 = math.radians(a.finger_open_deg)
    M = (B[0] + a.finger_l1 * math.cos(a1), B[1] + a.finger_l1 * math.sin(a1))
    a2 = math.radians(a.finger_open_deg - 2 * a.finger_curl_deg)
    T = (M[0] + a.finger_l2 * math.cos(a2), M[1] + a.finger_l2 * math.sin(a2))
    h = a.finger_t / 2
    hw = a.finger_w / 2
    L1, L2 = a.finger_l1, a.finger_l2
    prox = fuse([seg_part(B, M, h, -4, 4, -h, 9.5),
                 seg_part(B, M, h, -hw, hw, 9.5, L1 - 9.5),
                 seg_part(B, M, h, 4.5, hw, L1 - 9.6, L1 + h),
                 seg_part(B, M, h, -hw, -4.5, L1 - 9.6, L1 + h)])
    dist = fuse([seg_part(M, T, h, -4, 4, -h, 9.6), seg_part(M, T, h, -hw, hw, 9.5, L2 + h)])
    # nakładka chwytna po stronie wewnętrznej (ku osi)
    dpx, dpz = math.cos(a2), math.sin(a2)
    nx, nz = dpz, -dpx  # normalna ku osi
    pad = box(0, 26, -hw + 1, hw - 1, 0, 3)
    pad = moved(pad, App.Placement(V(M[0] + dpx * (L2 - 28) + nx * (h - 0.5), 0, M[1] + dpz * (L2 - 28) + nz * (h - 0.5)), App.Rotation(V(0, 1, 0), -math.degrees(a2) + 180)))
    pad.translate(V(dpx * 26, 0, dpz * 26))
    dist = fuse([dist, pad])
    pinB = fuse([cylY(3.5, -10, 10, *B), cylY(5, 10, 11.5, *B), cylY(5, -11.5, -10, *B)])
    pinM = fuse([cylY(3.5, -hw, hw, *M), cylY(5, hw, hw + 1.5, *M), cylY(5, -hw - 1.5, -hw, *M)])
    prox = solid_of(prox.cut([cylY(3.5, -20, 20, *B), cylY(3.5, -20, 20, *M)]))
    dist = solid_of(dist.cut(cylY(3.5, -20, 20, *M)))
    cheeks = [box(418 - 0.01, 430, ya, yb, 14, 34) for (ya, yb) in ((4.5, 10), (-10, -4.5))]
    cheeks = [fillet(c, 3, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.XMax > 429.9) for c in cheeks]
    cheeks = [solid_of(c.cut(cylY(3.5, -20, 20, *B))) for c in cheeks]
    return dict(prox=prox, dist=dist, pinB=pinB, pinM=pinM, cheeks=cheeks)


def build_arm_left():
    a = P.arm
    yw = P.body.W / 2
    A = "Ramie_L"
    yc = yw + a.shoulder_y_off
    hw = a.shoulder_w / 2
    hc = V(a.shoulder_x, yc, a.shoulder_z)
    # --- jarzmo barkowe (stałe) ---
    yi0 = yw + 6
    yi1 = yc - hw - 0.5
    yoke = fuse([box(-40, 40, yi0 - yc, yi1 - yc, -42, 42),
                 box(-28, 28, yi0 - yc, hw + 8, 36, 48),
                 box(-28, 28, hw + 0.5, hw + 8, -23, 48)])
    yoke = fuse([yoke, cylY(23, hw + 0.5, hw + 8, 0, 0)])
    yoke = solid_of(yoke.cut(cylY(10, -100, 100, 0, 0)))
    yoke_b = [place(bolt_head(), V(px, yi1 - yc, pz), V(0, 1, 0)) for (px, pz) in ((-34, 36), (34, 36), (-34, -36))]
    pin = fuse([cylY(10, yi0 - yc, hw + 8, 0, 0), cylY(14, hw + 8, hw + 12, 0, 0)])

    # --- części ruchome w układzie lokalnym (X wzdłuż belki) ---
    house = fuse([cylY(a.shoulder_r, -hw, hw, 0, 0), box(0, 48, -20, 20, -24, 24)])
    house = fillet(house, 3, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - a.shoulder_r) < 1e-6)
    house = solid_of(house.cut(cylY(10, -100, 100, 0, 0)))
    bw, bh = a.beam_w / 2, a.beam_h / 2
    bx0, bx1 = 48.5, 48.5 + a.beam_len
    beam = box(bx0, bx1, -bw, bw, -bh, bh)
    beam = fillet(beam, 4, lambda e: is_parallel(e, V(1, 0, 0)))
    beam = solid_of(beam.cut([box(bx0 + 10, bx1 - 10, -bw + 4, bw - 4, -bh + 4, bh - 4)] +
                             [cylY(10, -bw - 1, bw + 1, hx, 0) for hx in (140, 220)]))
    ribs = []
    for rx in (100, 180, 260):
        for s in (1, -1):
            ribs.append(box(rx - 3, rx + 3, min(s * bw, s * (bw + 3)), max(s * bw, s * (bw + 3)), -bh + 4, bh - 4))
    rail = box(80, 320, -a.rail_w / 2, a.rail_w / 2, bh, bh + a.rail_h)
    rail = solid_of(rail.cut([box(79, 321, a.rail_w / 2 - 2, a.rail_w / 2 + 1, bh + 4, bh + 7), box(79, 321, -a.rail_w / 2 - 1, -a.rail_w / 2 + 2, bh + 4, bh + 7)]))
    sx0 = a.slider_pos - a.slider_l / 2
    sl = box(sx0, sx0 + a.slider_l, -17, 17, bh + 0.5, bh + 26)
    sl = fillet(sl, 3, lambda e: is_parallel(e, V(1, 0, 0)) and e.BoundBox.ZMin > bh + 25)
    sl = solid_of(sl.cut(box(sx0 - 1, sx0 + a.slider_l + 1, -a.rail_w / 2 - 0.5, a.rail_w / 2 + 0.5, bh, bh + a.rail_h + 0.5)))
    sl_b = [place(socket_screw(6, 4), V(px, py, bh + 26), V(0, 0, 1)) for px in (sx0 + 10, sx0 + a.slider_l - 10) for py in (-10, 10)]
    lug1 = fillet(box(70, 86, -7, 7, -bh - 22, -bh + 0.01), 2, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.ZMax < -bh - 21)
    lug2 = fillet(box(300, 316, -7, 7, -bh - 22, -bh + 0.01), 2, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.ZMax < -bh - 21)
    beam = fuse([beam, lug1, lug2])
    beam = solid_of(beam.cut([cylY(3, -20, 20, 78, -bh - 14), cylY(3, -20, 20, 308, -bh - 14)]))
    barrel = fuse([cylX(12, 86.5, 230, 0, -bh - 14), cylX(14, 220, 230, 0, -bh - 14)])
    barrel = solid_of(barrel.cut(cylY(3, -20, 20, 78, -bh - 14)))
    rod = cylX(6, 230, 299.5, 0, -bh - 14)
    apins = compound([fuse([cylY(3, -10, 10, px, -bh - 14), cylY(4.5, 10, 11.5, px, -bh - 14), cylY(4.5, -11.5, -10, px, -bh - 14)]) for px in (78, 308)])
    # nadgarstek
    wr = fuse([cylX(34, bx1 + 0.5, bx1 + 6.5, 0, 0), cylX(a.wrist_r, bx1 + 6.5, bx1 + 6.5 + a.wrist_len, 0, 0)])
    wr = fillet(wr, 2, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - a.wrist_r) < 1e-6 and e.BoundBox.XMin > bx1 + 7)
    wr_b = [place(socket_screw(3.5, 2.5), V(bx1 + 6.5, 32.2 * math.cos(2 * math.pi * k / 8), 32.2 * math.sin(2 * math.pi * k / 8)), V(1, 0, 0)) for k in range(8)]
    wx = bx1 + 6.5 + a.wrist_len
    ring = cylX(31, wx + 0.5, wx + 6.5, 0, 0)
    ring = solid_of(ring.cut([box(wx, wx + 7, -2, 2, 27, 32), box(wx, wx + 7, -2, 2, -32, -27), box(wx, wx + 7, 27, 32, -2, 2), box(wx, wx + 7, -32, -27, -2, 2)]))
    palm = cylX(a.palm_r, wx + 7, 418, 0, 0)
    palm = fillet(palm, 3, lambda e: e.Curve.TypeId == "Part::GeomCircle" and e.BoundBox.XMin > 417)
    palm = fuse([palm, cylX(10, 417.9, 424, 0, 0)])
    # chwytak trójpalczasty
    fingers = []
    cheeks_all = []
    for k, phi in enumerate((90, 210, 330)):
        f = build_finger(a)
        rot = App.Placement(V(0, 0, 0), App.Rotation(V(1, 0, 0), phi - 90))
        fingers.append({kk: moved(vv, rot) for kk, vv in f.items() if kk != "cheeks"})
        cheeks_all += [moved(c, rot) for c in f["cheeks"]]
    palm = fuse([palm] + cheeks_all)
    # przewód wzdłuż belki
    gl1 = cylY(6, 20, 26, 41, 0)
    gl2 = cylY(6, bw, bw + 5, 335, 8)
    cab, _ = sweep_circle([V(41, 26.2, 0), V(55, 32, 8), V(120, 32, 14), V(250, 32, 14), V(318, 31, 10), V(335, bw + 5.2, 8)], 4)

    pl = App.Placement(hc, App.Rotation(V(0, 1, 0), -a.pitch_deg))
    L = lambda s: moved(s, pl)  # noqa: E731
    yp = App.Placement(hc, App.Rotation())
    add(A, "Stale", "Jarzmo_barkowe", "Jarzmo barkowe", moved(yoke, yp))
    add(A, "Stale", "Os_barku", "Oś barku", moved(pin, yp))
    add(A, "Stale", "Sruby_jarzma", "Śruba M6", moved(compound(yoke_b), yp))
    add(A, "Ruchome", "Obudowa_barku", "Wspornik barkowy (obudowa)", L(house))
    add(A, "Ruchome", "Belka_ramienia", "Belka ramienia", L(beam))
    add(A, "Ruchome", "Zebra_belki", "Żebro wzmacniające", L(compound(ribs)))
    add(A, "Ruchome", "Prowadnica_liniowa", "Prowadnica liniowa", L(rail))
    add(A, "Ruchome", "Suwak", "Suwak prowadnicy", L(sl))
    add(A, "Ruchome", "Sruby_suwaka", "Wkręt M5", L(compound(sl_b)))
    add(A, "Ruchome", "Silownik_cylinder", "Cylinder siłownika ramienia", L(barrel))
    add(A, "Ruchome", "Silownik_tloczysko", "Tłoczysko siłownika ramienia", L(rod))
    add(A, "Ruchome", "Sworznie_silownika", "Sworzeń siłownika", L(apins))
    add(A, "Ruchome", "Nadgarstek", "Przegub nadgarstka", L(wr))
    add(A, "Ruchome", "Wkrety_nadgarstka", "Wkręt M3", L(compound(wr_b)))
    add(A, "Ruchome", "Pierscien_obrotowy", "Pierścień obrotowy nadgarstka", L(ring))
    add(A, "Ruchome", "Dlon_chwytaka", "Dłoń chwytaka", L(palm))
    for k, f in enumerate(fingers):
        add(A, "Ruchome", "Palec_%d_czlon_1" % (k + 1), "Człon palca proksymalny", L(f["prox"]))
        add(A, "Ruchome", "Palec_%d_czlon_2" % (k + 1), "Człon palca dystalny", L(f["dist"]))
        add(A, "Ruchome", "Palec_%d_os_1" % (k + 1), "Oś przegubu palca", L(f["pinB"]))
        add(A, "Ruchome", "Palec_%d_os_2" % (k + 1), "Oś przegubu palca", L(f["pinM"]))
    add(A, "Ruchome", "Dlawiki_ramienia", "Dławik przewodu", L(compound([gl1, gl2])))
    add(A, "Ruchome", "Przewod_ramienia", "Przewód ramienia", L(cab))


# ---------------------------------------------------------------------------
# GŁOWICA OPTYCZNA
# ---------------------------------------------------------------------------
def camera_module():
    """Moduł kamery wzdłuż +X, oś w (0,0,0)."""
    hd = P.head
    R = hd.cam_r
    xr, xf = -55.0, 65.0
    hs = cylX(R, xr, xf, 0, 0)
    hs = fillet(hs, 5, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - R) < 1e-6)
    fins = [box(-16, 16, fy - 1, fy + 1, R - 6, R + 6) for fy in (-16, -8, 0, 8, 16)]
    blk = box(45, 64, -4, 4, R - 6, R + 2)
    boss = cylY(10, R - 3, R + 6, 0, 0)
    hs = fuse([hs] + fins + [blk, boss])
    out = {}
    out["Obudowa_kamery"] = ("Obudowa kamery", hs)
    rc = fuse([cylX(40, xr - 8, xr, 0, 0), cylX(7, xr - 16, xr - 8 + 0.01, 0, -20)])
    out["Pokrywa_tylna_kamery"] = ("Pokrywa tylna kamery", rc)
    rings = []
    xs = xf
    for i, (ro, ri) in enumerate(zip(hd.lens_rings, (30.0, 26.0, 22.5))):
        r = tube(ro, ri, hd.lens_ring_len, V(xs, 0, 0), V(1, 0, 0))
        grooves = []
        for gx in ([xs + 4, xs + 8] if i < 2 else [xs + 6]):
            tor = Part.makeTorus(ro, 1.0, V(gx, 0, 0), V(1, 0, 0))
            grooves.append(tor)
        r = solid_of(r.cut(grooves))
        r = chamfer(r, 1.0, lambda e, xe=xs + hd.lens_ring_len, rr=ro: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - rr) < 1e-6 and abs(e.BoundBox.XMin - xe) < 1e-6)
        out["Pierscien_soczewki_%d" % (i + 1)] = ("Pierścień soczewki", r)
        xs += hd.lens_ring_len
    xl1 = xs - 1
    lens = cylX(22, xl1 - 8, xl1, 0, 0)
    lens = solid_of(lens.cut(Part.makeSphere(55, V(xl1 + 55 - 2.5, 0, 0))))
    out["Soczewka_wklesla"] = ("Soczewka wklęsła", lens)
    oe = cylX(20, xf + 14, xf + 21, 0, 0)
    oe = fuse([oe, Part.makeSphere(28, V(xf + 21 - 28 + 3.5, 0, 0)).common(cylX(20, xf + 21 - 0.01, xf + 30, 0, 0))])
    out["Element_optyczny"] = ("Wewnętrzny element optyczny", oe)
    out["Przeslona"] = ("Przesłona", tube(29.5, 16, 1.5, V(xf, 0, 0), V(1, 0, 0)))
    hood = tube(R + 1.5, R - 1.5, hd.hood_len - 0.5, V(xf + 0.5, 0, 0), V(1, 0, 0))
    xe = xf + hd.hood_len
    cut = Part.Face(Part.makePolygon([V(xf + 15, -80, -R - 20), V(xf + 15, -80, -R - 2), V(xe, -80, 5), V(xe + 60, -80, 5), V(xe + 60, -80, -R - 20), V(xf + 15, -80, -R - 20)])).extrude(V(0, 160, 0))
    hood = solid_of(hood.cut(cut))
    out["Oslona_przeciwsloneczna"] = ("Osłona przeciwsłoneczna", hood)
    out["Wkrety_czola"] = ("Wkręt M2", compound([place(socket_screw(3, 2), V(xf, 42.2 * math.cos(2 * math.pi * (k + 0.5) / 6), 42.2 * math.sin(2 * math.pi * (k + 0.5) / 6)), V(1, 0, 0)) for k in range(6)]))
    out["Emiter_IR"] = ("Emiter IR", fuse([cylX(6, 45, 70, 0, R + 8), cylX(4.5, 70, 73, 0, R + 8)]))
    bands = []
    for bx in (-25, 25):
        bd = tube(50, R + 0.5, 14, V(bx - 7, 0, 0), V(1, 0, 0))
        lug = box(bx - 7, bx + 7, -(hd.cam_y - 34), -(hd.cam_y - 34) + 10, -12, 12)
        lug = solid_of(lug.cut(cylX(R + 0.5, bx - 8, bx + 8, 0, 0)))
        bands.append(fuse([bd, lug]))
    out["Obejmy_kamery"] = ("Obejma kamery z mocowaniem", compound(bands))
    out["Sruby_obejm"] = ("Wkręt M4", compound([place(socket_screw(5, 3), V(bx, 0, 50), V(0, 0, 1)) for bx in (-25, 25)]))
    out["Sruba_boczna"] = ("Śruba M6", place(bolt_head(9, 4), V(0, R + 6, 0), V(0, 1, 0)))
    return out


def build_head():
    hd = P.head
    A = "Glowica"
    bx, by = -60.0, 0.0
    z = P.body.z0 + P.body.H + 4  # nad gniazdem
    motor_c = V(bx - 66.5, by, 0)
    can = cylZ(14, z, z + 12, motor_c.x, motor_c.y)
    flange = cylZ(hd.base_r, z, z + hd.base_h, bx, by)
    flange = fillet(flange, 2, lambda e: e.Curve.TypeId == "Part::GeomCircle" and e.BoundBox.ZMin > z + hd.base_h - 0.1)
    flange = solid_of(flange.cut(cylZ(14.5, z - 1, z + hd.base_h + 1, motor_c.x, motor_c.y)))
    add(A, "Stale", "Podstawa_obrotnicy", "Podstawa obrotnicy", flange)
    zf = z + hd.base_h
    fb = [place(bolt_head(7, 3), V(bx + 57.5 * math.cos(2 * math.pi * k / 8 + 0.4), by + 57.5 * math.sin(2 * math.pi * k / 8 + 0.4), zf), V(0, 0, 1)) for k in range(8)]
    fb = [f for f in fb if (f.BoundBox.Center - motor_c).Length > 30 or True]
    fb = [f for f in fb if math.hypot(f.BoundBox.Center.x - motor_c.x, f.BoundBox.Center.y - motor_c.y) > 20]
    add(A, "Stale", "Sruby_podstawy", "Śruba M5", compound(fb))
    add(A, "Stale", "Silnik_obrotu", "Silnik obrotu głowicy", fillet(can, 1.5))
    zg0 = zf + 0.5
    pin = cylZ(12, zg0, zg0 + 8, motor_c.x, motor_c.y)
    pin = fuse([pin] + [rot_about(box(motor_c.x + 11, motor_c.x + 14, motor_c.y - 1.5, motor_c.y + 1.5, zg0, zg0 + 8), V(motor_c.x, motor_c.y, 0), V(0, 0, 1), k * 30) for k in range(12)])
    pin = solid_of(pin.cut(cylZ(13.95, zg0 - 1, zg0 + 9, motor_c.x, motor_c.y).cut(cylZ(13.5, zg0 - 1, zg0 + 9, motor_c.x, motor_c.y))))
    add(A, "Ruchome", "Zebnik_napedowy", "Zębnik napędu obrotu", solid_of(pin.common(cylZ(14, zg0, zg0 + 8, motor_c.x, motor_c.y))))
    # wieżyczka z wieńcem zębatym
    gear = cylZ(48, zg0, zg0 + 8, bx, by)
    gteeth = [rot_about(box(bx + 47, bx + 51.5, by - 2, by + 2, zg0, zg0 + 8), V(bx, by, 0), V(0, 0, 1), k * 9) for k in range(40)]
    zt0 = zg0 + 8
    tur = cylZ(hd.turret_r, zt0 - 0.01, zt0 + hd.turret_h, bx, by)
    lugs = [cylY(12, by + s * hd.turret_r - (12 if s < 0 else 0) * 0 - (8 if s < 0 else 0), by + s * hd.turret_r + (8 if s > 0 else 0), bx, zt0 + 22) for s in (1, -1)]
    lugs = [cylY(12, by + hd.turret_r - 4, by + hd.turret_r + 8, bx, zt0 + 22), cylY(12, by - hd.turret_r - 8, by - hd.turret_r + 4, bx, zt0 + 22)]
    tur = fuse([gear] + gteeth + [tur] + lugs)
    tur = fillet(tur, 4, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - hd.turret_r) < 1e-6 and e.BoundBox.ZMin > zt0 + hd.turret_h - 0.1)
    add(A, "Ruchome", "Wiezyczka_obrotowa", "Wieżyczka obrotowa z wieńcem", tur)
    add(A, "Ruchome", "Sruby_wiezyczki", "Śruba M6", compound([place(bolt_head(), V(bx, by + s * (hd.turret_r + 8), zt0 + 22), V(0, s, 0)) for s in (1, -1)]))
    # maszt teleskopowy
    zm = zt0 + hd.turret_h
    r1, r2, r3 = hd.mast_r
    l1, l2, l3 = hd.mast_len
    w = hd.mast_wall
    ov = hd.mast_overlap
    s1 = tube(r1, r1 - w, l1, V(bx, by, zm), V(0, 0, 1))
    z1t = zm + l1
    s2b = z1t - ov
    s2 = tube(r2, r2 - w, l2, V(bx, by, s2b), V(0, 0, 1))
    z2t = s2b + l2
    s3b = z2t - ov
    s3 = tube(r3, r3 - w, l3, V(bx, by, s3b), V(0, 0, 1))
    z3t = s3b + l3
    gls = [cylX(5, bx - r3 - 8, bx - r3 + 2.5, by + s * 9, z3t - 22) for s in (1, -1)]
    s3 = fuse([s3] + gls)
    s3 = solid_of(s3.cut([cylX(3, bx - r3 - 10, bx - r3 + 4, by + s * 9, z3t - 22) for s in (1, -1)]))
    add(A, "Ruchome", "Maszt_segment_1", "Segment masztu 1", s1)
    add(A, "Ruchome", "Maszt_segment_2", "Segment masztu 2", s2)
    add(A, "Ruchome", "Maszt_segment_3", "Segment masztu 3", s3)
    c1 = fuse([tube(r1 + 4, r2 + 0.5, 8, V(bx, by, z1t), V(0, 0, 1)), box(bx + r1 + 3, bx + r1 + 16, by - 4, by + 4, z1t, z1t + 8)])
    c2 = fuse([tube(r2 + 4, r3 + 0.5, 7, V(bx, by, z2t), V(0, 0, 1)), box(bx + r2 + 3, bx + r2 + 14, by - 4, by + 4, z2t, z2t + 7)])
    add(A, "Ruchome", "Kolnierz_zaciskowy_1", "Kołnierz zaciskowy masztu", c1)
    add(A, "Ruchome", "Kolnierz_zaciskowy_2", "Kołnierz zaciskowy masztu", c2)
    ch = box(bx - r1 - 9, bx - r1 + 3, by - 8, by + 8, zm + 8, z1t - 4)
    ch = solid_of(ch.cut(cylZ(r1, zm, z1t, bx, by)))
    ch = solid_of(ch.cut(box(bx - r1 - 6, bx - r1 + 1, by - 5, by + 5, zm + 7, z1t - 3)))
    add(A, "Ruchome", "Oslona_przewodow_masztu", "Osłona przewodów masztu", ch)
    # widelec i przegub pochylenia
    fz0 = z3t
    tz = fz0 + 25.5  # oś pochylenia
    fork = fuse([cylZ(24, fz0, fz0 + 8, bx, by)] +
                [box(bx - 16, bx + 16, by + ya, by + yb, fz0 + 7.99, tz + 14) for (ya, yb) in ((26, 34), (-34, -26))])
    fork = fillet(fork, 6, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.ZMin > tz + 13.9)
    fork = solid_of(fork.cut(cylY(6, by - 50, by + 50, bx, tz)))
    add(A, "Ruchome", "Widelec_glowicy", "Widelec przegubu pochylenia", fork)
    tpin = fuse([cylY(6, by - 34, by + 34, bx, tz), cylY(9, by + 34, by + 38, bx, tz), cylY(9, by - 38, by - 34, bx, tz)])
    zc = tz + 32  # oś kamer
    bridge = fuse([cylY(14, by - 25.5, by + 25.5, bx, tz), box(bx - 14, bx + 14, by - 25.5, by + 25.5, tz, tz + 18),
                   box(bx - 20, bx + 20, by - 34, by + 34, tz + 18, tz + 46)])
    bridge = fillet(bridge, 3, lambda e: is_parallel(e, V(0, 1, 0)) and e.BoundBox.ZMin > tz + 45)
    bridge = solid_of(bridge.cut(cylY(6, by - 50, by + 50, bx, tz)))
    piv = V(bx, by, tz)
    T = lambda s: rot_about(s, piv, V(0, 1, 0), hd.tilt_deg)  # noqa: E731
    add(A, "Ruchome", "Sworzen_pochylenia", "Sworzeń przegubu pochylenia", tpin)
    add(A, "Ruchome", "Mostek_kamer", "Mostek modułów optycznych", T(bridge))
    cam = camera_module()
    for side, sgn in (("L", 1), ("P", -1)):
        for key, (typ, shp) in cam.items():
            s = shp.copy()
            if sgn < 0:
                s = mirror_y(s)
            s.translate(V(bx, by + sgn * hd.cam_y, zc))
            add(A, "Ruchome", "%s_%s" % (key, side), typ, T(s))
        # przewód od dławika kamery do masztu
        g = T(Part.Vertex(V(bx - 55 - 16, by + sgn * hd.cam_y, zc - 20))).Point
        pts = [g + V(-0.2, 0, 0), g + V(-22, 0, -6), V(bx - 95, by + sgn * 60, zc - 45), V(bx - 70, by + sgn * 24, z3t - 12), V(bx - r3 - 8.2, by + sgn * 9, z3t - 22)]
        cab, _ = sweep_circle(pts, 4)
        add(A, "Ruchome", "Przewod_kamery_%s" % side, "Przewód kamery", cab)
    # opaski przewodów
    return dict(z_cam=zc, z_tilt=tz, z_top=zc + hd.cam_r)


# ---------------------------------------------------------------------------
# DETALE
# ---------------------------------------------------------------------------
def build_details():
    A = "Detale"
    an = P.antenna
    z1 = P.body.z0 + P.body.H
    base = fuse([cylZ(an.base_r, z1, z1 + 8, an.x, an.y), moved(hex_prism(20, 4), App.Placement(V(an.x, an.y, z1 + 8 - 0.01), App.Rotation()))])
    add(A, "Stale", "Antena_podstawa", "Podstawa anteny", base)
    zs0 = z1 + 12 + an.wire_r + 0.4
    h = an.spring_pitch * an.spring_turns
    spring = helix_spring(an.spring_pitch, h, an.spring_r, an.wire_r, V(an.x, an.y, zs0))
    add(A, "Ruchome", "Antena_sprezyna", "Sprężyna anteny (helisa)", spring)
    zc0 = zs0 + h + an.wire_r + 0.4
    cap = fuse([cylZ(11, zc0, zc0 + 8, an.x, an.y), cylZ(5, z1 + 12, zs0 + h + an.wire_r + 0.41, an.x, an.y) if False else cylZ(11, zc0, zc0 + 0.1, an.x, an.y)])
    core = cylZ(4, z1 + 12, zc0, an.x, an.y)
    add(A, "Ruchome", "Antena_rdzen", "Rdzeń sprężyny", core)
    add(A, "Ruchome", "Antena_tulejka", "Tulejka anteny", cylZ(11, zc0, zc0 + 8, an.x, an.y))
    rod = fuse([cylZ(an.rod_r, zc0 + 8, zc0 + 8 + an.rod_len, an.x, an.y), Part.makeSphere(5, V(an.x, an.y, zc0 + 8 + an.rod_len + 3))])
    add(A, "Ruchome", "Antena_pret", "Pręt anteny", rod)
    # kogut ostrzegawczy
    bx, by = 160.0, 100.0
    bb = cylZ(18, z1, z1 + 10, bx, by)
    lens = fuse([cylZ(13, z1 + 10, z1 + 26, bx, by), Part.makeSphere(13, V(bx, by, z1 + 26)).common(cylZ(13, z1 + 26, z1 + 40, bx, by))])
    cage = [cylZ(1.5, z1 + 10, z1 + 42, bx + 16.5 * math.cos(k * math.pi / 2 + 0.785), by + 16.5 * math.sin(k * math.pi / 2 + 0.785)) for k in range(4)]
    cage.append(tube(18, 15, 3, V(bx, by, z1 + 42), V(0, 0, 1)))
    add(A, "Stale", "Kogut_podstawa", "Podstawa lampy ostrzegawczej", bb)
    add(A, "Stale", "Kogut_klosz", "Klosz lampy ostrzegawczej", lens)
    add(A, "Stale", "Kogut_oslona", "Osłona lampy ostrzegawczej", fuse(cage))
    # uchwyty transportowe
    hs = []
    for yy in (-140, 140):
        hs.append(fuse([cylZ(10, z1, z1 + 3, 40, yy), cylZ(10, z1, z1 + 3, 130, yy), cylZ(6, z1 + 2.9, z1 + 32, 40, yy), cylZ(6, z1 + 2.9, z1 + 32, 130, yy),
                        cylX(6, 40, 130, yy, z1 + 32), Part.makeSphere(6, V(40, yy, z1 + 32)), Part.makeSphere(6, V(130, yy, z1 + 32))]))
    add(A, "Stale", "Uchwyty_transportowe", "Uchwyt transportowy", compound(hs))
    # reflektory przednie
    x1 = P.body.L / 2
    lamps, glass, guards = [], [], []
    for yy in (-140, 140):
        hsg = cylX(16, x1, x1 + 14, yy, 410)
        hsg = solid_of(hsg.cut(cylX(12, x1 + 8, x1 + 15, yy, 410)))
        hsg = fillet(hsg, 2, lambda e: e.Curve.TypeId == "Part::GeomCircle" and abs(e.Curve.Radius - 16) < 1e-6 and e.BoundBox.XMin > x1 + 13)
        lamps.append(hsg)
        glass.append(fuse([cylX(11.5, x1 + 8, x1 + 12, yy, 410), Part.makeSphere(20, V(x1 + 12 - 20 + 3, yy, 410)).common(cylX(11.5, x1 + 12 - 0.01, x1 + 16, yy, 410))]))
        g = [cylY(1.5, yy - 15, yy + 15, x1 + 18, 410 + dz) for dz in (-5, 5)] + [cylX(1.5, x1 + 14 - 0.01, x1 + 18, yy + s * 15, 410 + dz) for s in (1, -1) for dz in (-5, 5)]
        guards.append(fuse(g))
    add(A, "Stale", "Reflektory_obudowy", "Obudowa reflektora", compound(lamps))
    add(A, "Stale", "Reflektory_szyby", "Szyba reflektora", compound(glass))
    add(A, "Stale", "Reflektory_kratki", "Osłona reflektora", compound(guards))
    # hak holowniczy
    x0 = -P.body.L / 2
    hook = fuse([box(x0 - 10, x0, -30, 30, 85, 120), cylY(6, -22, 22, x0 - 20, 100)])
    hook = fuse([hook, box(x0 - 26, x0 - 9.99, -22, -14, 94, 106), box(x0 - 26, x0 - 9.99, 14, 22, 94, 106)])
    hook = solid_of(hook.cut(cylY(6, -40, 40, x0 - 20, 100)))
    add(A, "Stale", "Zaczep_holowniczy", "Zaczep holowniczy", hook)
    add(A, "Stale", "Sworzen_zaczepu", "Sworzeń zaczepu", fuse([cylY(6, -26, 26, x0 - 20, 100), cylY(9, 26, 29, x0 - 20, 100)]))
    add(A, "Stale", "Sruby_zaczepu", "Śruba M6", compound([place(bolt_head(), V(x0 - 10, py, pz), V(-1, 0, 0)) for py in (-24, 24) for pz in (88, 116)]))


# ---------------------------------------------------------------------------
def main():
    t0 = time.time()
    build_body()
    print("korpus", len(REG), round(time.time() - t0, 1))
    tr = build_track("L")
    print("gasienica", tr, round(time.time() - t0, 1))
    # gąsienica prawa = lustro lewej
    for e in [e for e in REG if e["asm"] == "Gasienica_L"]:
        REG.append(dict(asm="Gasienica_P", grp=e["grp"], name=e["name"] + "_P", typ=e["typ"], shape=mirror_y(e["shape"])))
    for e in REG:
        if e["asm"] == "Gasienica_L" and not e["name"].endswith("_L"):
            e["name"] += "_L"
    build_arm_left()
    for e in [e for e in REG if e["asm"] == "Ramie_L"]:
        REG.append(dict(asm="Ramie_P", grp=e["grp"], name=e["name"] + "_P", typ=e["typ"], shape=mirror_y(e["shape"])))
    for e in REG:
        if e["asm"] == "Ramie_L" and not e["name"].endswith("_L"):
            e["name"] += "_L"
    print("ramiona", len(REG), round(time.time() - t0, 1))
    hd = build_head()
    print("glowica", hd, round(time.time() - t0, 1))
    build_details()
    print("detale", len(REG), round(time.time() - t0, 1))
    return tr, hd


def write_document(tr, hd):
    src = os.path.join(ROOT, "cad", "source", "KOMPAKT-7.FCStd")
    stp = os.path.join(ROOT, "cad", "exports", "KOMPAKT-7.step")
    if "KOMPAKT7" in App.listDocuments():
        App.closeDocument("KOMPAKT7")
    doc = App.newDocument("KOMPAKT7")
    root = doc.addObject("App::Part", "KOMPAKT_7")
    root.Label = "KOMPAKT-7"
    groups = {}
    for akey, alabel in ASSEMBLIES.items():
        ap = doc.addObject("App::Part", akey)
        ap.Label = akey
        root.addObject(ap)
        groups[akey] = {"_": ap}
    for e in REG:
        gk = groups[e["asm"]]
        if e["grp"] not in gk:
            sub = doc.addObject("App::Part", "%s_%s" % (e["asm"], e["grp"]))
            sub.Label = "%s_%s" % (e["asm"], e["grp"])
            gk["_"].addObject(sub)
            gk[e["grp"]] = sub
        f = doc.addObject("Part::Feature", e["name"])
        f.Label = e["name"]
        f.Shape = e["shape"]
        f.addProperty("App::PropertyString", "Zespol", "KOMPAKT7")
        f.addProperty("App::PropertyString", "Typ", "KOMPAKT7")
        f.addProperty("App::PropertyBool", "Ruchoma", "KOMPAKT7")
        f.Zespol = e["asm"]
        f.Typ = e["typ"]
        f.Ruchoma = e["grp"] in ("Ruchome", "Ogniwa")
        gk[e["grp"]].addObject(f)
    # arkusz parametrów
    sh = doc.addObject("Spreadsheet::Sheet", "Parametry")
    sh.set("A1", "Parametr")
    sh.set("B1", "Wartość [mm]")
    row = 2
    flat = []
    for sec, vals in as_dict().items():
        if isinstance(vals, dict):
            for k, v in vals.items():
                if isinstance(v, (int, float)):
                    flat.append(("%s.%s" % (sec, k), v))
    flat += [("track.pitch_real", round(tr["pitch"], 3)), ("track.links_per_side", tr["n"]), ("track.perimeter", round(tr["perim"], 2)),
             ("head.camera_axis_z", round(hd["z_cam"], 2))]
    for k, v in flat:
        sh.set("A%d" % row, k)
        sh.set("B%d" % row, str(v))
        alias = k.replace(".", "_")
        try:
            sh.setAlias("B%d" % row, alias)
        except Exception:
            pass
        row += 1
    doc.recompute()
    doc.saveAs(src)
    import Import
    Import.export([root], stp)
    return src, stp


if not getattr(App, "_K7_BUILT", False):
    App._K7_BUILT = True
    tr, hd = main()
    src, stp = write_document(tr, hd)
    nsol = sum(len(e["shape"].Solids) for e in REG)
    vol = sum(e["shape"].Volume for e in REG)
    print("OBIEKTY", len(REG), "BRYLY", nsol, "OBJETOSC", round(vol, 1))
    print("ZAPISANO", src, stp)
