"""KOMPAKT-7 - arkusze rysunkowe SVG generowane z geometrii FCStd.

Rzuty HLR: TechDraw.projectEx (bez GUI, bez obiektów TechDraw w dokumencie).
Użycie: FreeCADCmd make_drawings.py [master|head|body|track|arm|exploded ...]
"""
import os
import sys
import math
import datetime
import html

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.environ.get("K7_SCRIPTS", os.getcwd())
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "design"))
sys.path.insert(0, HERE)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import TechDraw  # noqa: E402
from params import P  # noqa: E402

V = App.Vector
SRC = os.path.join(ROOT, "cad", "source", "KOMPAKT-7.FCStd")
BP = os.path.join(ROOT, "presentation", "blueprints")
EX = os.path.join(ROOT, "presentation", "exploded")
TODAY = datetime.date.today().isoformat()

BG = "#0b1f3a"
VIS = "#cfe6ff"
HID = "#6f93c4"
AXC = "#8fb8e8"
DIMC = "#ffffff"
FONT = "'ISOCPEUR','osifont','DejaVu Sans Condensed','Arial Narrow',Arial,sans-serif"

ASM_LABEL = {"Korpus": "Korpus / prasa", "Glowica": "Głowica optyczna", "Ramie": "Ramię L/P", "Gasienica": "Gąsienica L/P",
             "Detale": "Detale", "Ramie_L": "Ramię lewe", "Ramie_P": "Ramię prawe", "Gasienica_L": "Gąsienica lewa",
             "Gasienica_P": "Gąsienica prawa"}
ASM_ORDER = ["Korpus", "Glowica", "Ramie", "Gasienica", "Detale"]


def log(*a):
    print(*a)
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Rzutowanie
# ---------------------------------------------------------------------------
def view_matrix(d, up):
    w = V(*d)
    w.normalize()
    upv = V(*up)
    u = upv.cross(w)
    u.normalize()
    v = w.cross(u)
    return App.Matrix(u.x, u.y, u.z, 0, v.x, v.y, v.z, 0, w.x, w.y, w.z, 0, 0, 0, 0, 1)


def polyl(edges, defl):
    out = []
    for e in edges:
        try:
            if e.Curve.TypeId == "Part::GeomLine":
                pts = [e.Vertexes[0].Point, e.Vertexes[-1].Point]
            else:
                pts = e.discretize(Deflection=defl)
        except Exception:
            try:
                pts = e.discretize(12)
            except Exception:
                continue
        if len(pts) >= 2:
            out.append([(p.x, p.y) for p in pts])
    return out


def plen(pl):
    return sum(math.hypot(pl[i + 1][0] - pl[i][0], pl[i + 1][1] - pl[i][1]) for i in range(len(pl) - 1))


class View:
    def __init__(self, shapes, d, up, scale, hidden_min=None, pre=None, name="", label=""):
        self.M = view_matrix(d, up)
        self.pre = pre
        self.k = scale
        self.name = name
        self.label = label
        comp = Part.makeCompound([s.copy() for s in shapes])
        if pre is not None:
            comp.transformShape(pre.toMatrix())
        comp.transformShape(self.M)
        r = TechDraw.projectEx(comp, V(0, 0, 1))
        defl = max(0.04 / scale, 0.05)
        g = lambda i: polyl(r[i].Edges, defl) if r[i] and not r[i].isNull() else []  # noqa: E731
        self.vis = g(0) + g(3)
        self.smooth = g(1)
        self.hid = []
        if hidden_min is not None:
            self.hid = [p for p in g(5) + g(8) if plen(p) >= hidden_min]
        pts = [q for pl in self.vis for q in pl]
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        self.bb = (min(xs), max(xs), min(ys), max(ys))
        self.w = (self.bb[1] - self.bb[0]) * scale
        self.h = (self.bb[3] - self.bb[2]) * scale
        self.cx = self.cy = 0

    def place(self, cx, cy):
        self.cx, self.cy = cx, cy
        return self

    @property
    def x0(self):
        return self.cx - self.w / 2

    @property
    def x1(self):
        return self.cx + self.w / 2

    @property
    def y0(self):
        return self.cy - self.h / 2

    @property
    def y1(self):
        return self.cy + self.h / 2

    def uv(self, u, v):
        uc = (self.bb[0] + self.bb[1]) / 2
        vc = (self.bb[2] + self.bb[3]) / 2
        return (self.cx + self.k * (u - uc), self.cy - self.k * (v - vc))

    def P(self, p):
        q = V(p)
        if self.pre is not None:
            q = self.pre.multVec(q)
        q = self.M.multVec(q)
        return self.uv(q.x, q.y)

    def paths(self, clip=None):
        def d(pls):
            parts = []
            for pl in pls:
                pp = [self.uv(*q) for q in pl]
                segs = clip_poly(pp, clip) if clip else [pp]
                for sg in segs:
                    if len(sg) < 2:
                        continue
                    parts.append("M%.2f %.2f" % sg[0] + "".join("L%.2f %.2f" % q for q in sg[1:]))
            return " ".join(parts)
        out = []
        if self.hid:
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.18" stroke-dasharray="1.6 0.9" stroke-linecap="round"/>' % (d(self.hid), HID))
        if self.smooth:
            out.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.13" stroke-opacity="0.55" stroke-linecap="round"/>' % (d(self.smooth), VIS))
        out.append('<path d="%s" fill="none" stroke="%s" stroke-width="0.35" stroke-linecap="round" stroke-linejoin="round"/>' % (d(self.vis), VIS))
        return "\n".join(out)


def clip_poly(pts, rect):
    x0, y0, x1, y1 = rect
    out, cur = [], []

    def clip_seg(p, q):
        dx, dy = q[0] - p[0], q[1] - p[1]
        t0, t1 = 0.0, 1.0
        for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
            if pp == 0:
                if qq < 0:
                    return None
            else:
                t = qq / pp
                if pp < 0:
                    t0 = max(t0, t)
                else:
                    t1 = min(t1, t)
        if t0 > t1:
            return None
        return (p[0] + t0 * dx, p[1] + t0 * dy), (p[0] + t1 * dx, p[1] + t1 * dy), t0 > 0, t1 < 1

    for i in range(len(pts) - 1):
        r = clip_seg(pts[i], pts[i + 1])
        if r is None:
            if cur:
                out.append(cur)
                cur = []
            continue
        a, b, cut_a, cut_b = r
        if not cur or cut_a:
            if cur:
                out.append(cur)
            cur = [a]
        cur.append(b)
        if cut_b:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------------------
# Arkusz
# ---------------------------------------------------------------------------
class Sheet:
    def __init__(self, fmt, title, scale_txt, no, tot, fname, folder=BP):
        self.W, self.H = {"A1": (841, 594), "A2": (594, 420), "A3": (420, 297)}[fmt]
        self.fmt = fmt
        self.title = title
        self.scale_txt = scale_txt
        self.no, self.tot = no, tot
        self.fname = fname
        self.folder = folder
        self.el = []
        big = fmt == "A1"
        self.fs = 3.5 if big else 2.5      # tekst wymiarów
        self.fl = 5.0 if big else 3.5      # etykiety widoków
        self.arrow = 3.0 if big else 2.2
        self.ml = 20
        self.m = 10
        self.defs = ['<pattern id="hatch" patternUnits="userSpaceOnUse" width="1.4" height="1.4" patternTransform="rotate(45)">'
                     '<line x1="0" y1="0" x2="0" y2="1.4" stroke="%s" stroke-width="0.16"/></pattern>' % VIS]

    def add(self, s):
        self.el.append(s)

    def text(self, x, y, s, size=None, anchor="middle", weight="normal", fill=DIMC, rot=0, extra=""):
        size = size or self.fs
        tr = ' transform="rotate(%.1f %.2f %.2f)"' % (rot, x, y) if rot else ""
        self.add('<text x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s" font-weight="%s" fill="%s"%s%s>%s</text>' %
                 (x, y, size, anchor, weight, fill, tr, extra, html.escape(str(s))))

    def line(self, x1, y1, x2, y2, col=DIMC, w=0.18, dash=None):
        ds = ' stroke-dasharray="%s"' % dash if dash else ""
        self.add('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="%.2f"%s/>' % (x1, y1, x2, y2, col, w, ds))

    def axis(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, AXC, 0.18, "9 1.5 1.2 1.5")

    def cross(self, x, y, r=4):
        self.axis(x - r, y, x + r, y)
        self.axis(x, y - r, x, y + r)

    def arrowhead(self, x, y, ux, uy):
        a = self.arrow
        b = a * 0.3
        px, py = -uy, ux
        self.add('<path d="M%.2f %.2f L%.2f %.2f L%.2f %.2f Z" fill="%s"/>' % (
            x, y, x - ux * a + px * b, y - uy * a + py * b, x - ux * a - px * b, y - uy * a - py * b, DIMC))

    def dim(self, p1, p2, off, value, ref, horiz=True, txt=None, side=1):
        """Wymiar liniowy. p1,p2 - punkty na papierze; off - odsunięcie linii wymiarowej."""
        (x1, y1), (x2, y2) = p1, p2
        g = 1.5
        if horiz:
            yd = off
            for (x, y) in ((x1, y1), (x2, y2)):
                s = 1 if yd > y else -1
                self.line(x, y + s * g, x, yd + s * 2.0)
            xa, xb = min(x1, x2), max(x1, x2)
            self.line(xa, yd, xb, yd)
            self.arrowhead(xa, yd, -1, 0)
            self.arrowhead(xb, yd, 1, 0)
            self.text((xa + xb) / 2, yd - 1.2, txt or "%d" % round(value),
                      extra=' data-dim="%d" data-ref="%s"' % (round(value), ref))
        else:
            xd = off
            for (x, y) in ((x1, y1), (x2, y2)):
                s = 1 if xd > x else -1
                self.line(x + s * g, y, xd + s * 2.0, y)
            ya, yb = min(y1, y2), max(y1, y2)
            self.line(xd, ya, xd, yb)
            self.arrowhead(xd, ya, 0, -1)
            self.arrowhead(xd, yb, 0, 1)
            self.text(xd - 1.2, (ya + yb) / 2, txt or "%d" % round(value), rot=-90,
                      extra=' data-dim="%d" data-ref="%s"' % (round(value), ref))

    def balloon(self, ax, ay, bx, by, n, r=None):
        r = r or (4.2 if self.fmt == "A1" else 3.2)
        dx, dy = ax - bx, ay - by
        L = math.hypot(dx, dy) or 1
        self.line(bx + dx / L * r, by + dy / L * r, ax, ay, DIMC, 0.18)
        self.add('<circle cx="%.2f" cy="%.2f" r="0.7" fill="%s"/>' % (ax, ay, DIMC))
        self.add('<circle cx="%.2f" cy="%.2f" r="%.2f" fill="%s" stroke="%s" stroke-width="0.3"/>' % (bx, by, r, BG, DIMC))
        self.text(bx, by + r * 0.38, str(n), size=r * 1.0, weight="bold")

    def view_label(self, v, txt, dy=None):
        y = v.y1 + (dy if dy is not None else self.fl + 4)
        self.text(v.cx, y, txt, size=self.fl * 0.8, weight="bold")

    def frame(self):
        W, H, m, ml = self.W, self.H, self.m, self.ml
        out = ['<rect x="0" y="0" width="%d" height="%d" fill="%s"/>' % (W, H, BG)]
        out.append('<rect x="5" y="5" width="%d" height="%d" fill="none" stroke="%s" stroke-width="0.25"/>' % (W - 10, H - 10, VIS))
        out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="%s" stroke-width="0.7"/>' % (ml, m, W - ml - m, H - 2 * m, VIS))
        cols, rows = 8, "ABCDEF"
        fw = (W - ml - m) / cols
        fh = (H - 2 * m) / len(rows)
        zs = 3.2 if self.fmt == "A1" else 2.5
        for i in range(cols + 1):
            x = ml + i * fw
            out.append('<line x1="%.2f" y1="5" x2="%.2f" y2="%d" stroke="%s" stroke-width="0.25"/>' % (x, x, m, VIS))
            out.append('<line x1="%.2f" y1="%d" x2="%.2f" y2="%d" stroke="%s" stroke-width="0.25"/>' % (x, H - m, x, H - 5, VIS))
            if i < cols:
                for yy in (8.6, H - 6.4):
                    out.append('<text x="%.2f" y="%.2f" font-size="%.1f" text-anchor="middle" fill="%s">%d</text>' % (x + fw / 2, yy + (zs - 3.2) / 2, zs, VIS, i + 1))
        for j in range(len(rows) + 1):
            y = m + j * fh
            out.append('<line x1="5" y1="%.2f" x2="%d" y2="%.2f" stroke="%s" stroke-width="0.25"/>' % (y, ml, y, VIS))
            out.append('<line x1="%d" y1="%.2f" x2="%d" y2="%.2f" stroke="%s" stroke-width="0.25"/>' % (W - m, y, W - 5, y, VIS))
            if j < len(rows):
                for xx in (12.5 if ml > 10 else 7.5, W - 7.5):
                    out.append('<text x="%.2f" y="%.2f" font-size="%.1f" text-anchor="middle" fill="%s">%s</text>' % (xx, y + fh / 2 + 1.1, zs, VIS, rows[j]))
        # znaczniki centrowania
        for (x1, y1, x2, y2) in ((W / 2, 0, W / 2, 10), (W / 2, H - 10, W / 2, H), (0, H / 2, ml, H / 2), (W - 10, H / 2, W, H / 2)):
            out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.7"/>' % (x1, y1, x2, y2, VIS))
        self.el = out + self.el

    def title_block(self, subtitle, extra_rows=()):
        big = self.fmt == "A1"
        w = 180
        rh = 9 if big else 7
        rows = 6
        x0 = self.W - self.m - w
        y0 = self.H - self.m - rh * rows
        s = 1.0 if big else 0.8
        out = []
        out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="%s" stroke="%s" stroke-width="0.7"/>' % (x0, y0, w, rh * rows, BG, VIS))
        for i in range(1, rows):
            xa = x0 if i in (2, 3, 4, 5) else x0
            out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.25"/>' % (xa, y0 + i * rh, x0 + w, y0 + i * rh, VIS))
        for xx, r0, r1 in ((x0 + 60, 2, 6), (x0 + 120, 2, 6)):
            out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="%s" stroke-width="0.25"/>' % (xx, y0 + r0 * rh, xx, y0 + r1 * rh, VIS))

        def cell(x, row, lab, val, vs=3.2, bold=False):
            out.append('<text x="%.2f" y="%.2f" font-size="%.2f" fill="%s">%s</text>' % (x + 1.5, y0 + row * rh + 2.6 * s, 1.9 * s, AXC, html.escape(lab)))
            out.append('<text x="%.2f" y="%.2f" font-size="%.2f" fill="%s" font-weight="%s">%s</text>' % (x + 1.5, y0 + (row + 1) * rh - 1.6 * s, vs * s, DIMC, "bold" if bold else "normal", html.escape(val)))
        cell(x0, 0, "PROJEKT", "KOMPAKT-7  autonomiczny robot-kompaktor", 4.0, True)
        cell(x0, 1, "NAZWA ARKUSZA", subtitle, 3.6, True)
        cell(x0, 2, "SKALA", self.scale_txt)
        cell(x0 + 60, 2, "ARKUSZ", "%d / %d" % (self.no, self.tot))
        cell(x0 + 120, 2, "FORMAT", "%s poziomo" % self.fmt)
        cell(x0, 3, "DATA", TODAY)
        cell(x0 + 60, 3, "NR RYSUNKU", "K7-%02d" % self.no)
        cell(x0 + 120, 3, "MATERIAŁ", "S235 / lakier żółty")
        cell(x0, 4, "JEDNOSTKI", "wymiary projektowe, mm")
        cell(x0 + 60, 4, "ŹRÓDŁO", "KOMPAKT-7.FCStd")
        cell(x0 + 120, 4, "UKŁAD", "X przód, Z góra")
        cell(x0, 5, "OPRACOWAŁ", "Konstrukcja K7")
        cell(x0 + 60, 5, "SPRAWDZIŁ", "qa_check.py")
        cell(x0 + 120, 5, "STATUS", "projekt koncepcyjny")
        self.el += out
        return x0, y0

    def save(self):
        self.frame()
        os.makedirs(self.folder, exist_ok=True)
        svg = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" width="%dmm" height="%dmm" viewBox="0 0 %d %d" font-family="%s">' % (self.W, self.H, self.W, self.H, FONT.replace("'", "&apos;").replace("&apos;", "'")),
               '<title>KOMPAKT-7 - %s</title>' % html.escape(self.title)]
        svg.append("<defs>%s</defs>" % "".join(self.defs))
        svg += self.el
        svg.append("</svg>")
        path = os.path.join(self.folder, self.fname)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(svg))
        log("zapisano", path, "%.1f MB" % (os.path.getsize(path) / 1e6))
        return path


# ---------------------------------------------------------------------------
# Dane modelu
# ---------------------------------------------------------------------------
class Model:
    def __init__(self):
        self.doc = App.openDocument(SRC)
        self.feats = [o for o in self.doc.Objects if o.TypeId == "Part::Feature"]
        self.byname = {o.Name: o for o in self.feats}

    def shapes(self, asm=None, names=None, pred=None):
        out = []
        for o in self.feats:
            if asm and o.Zespol not in (asm if isinstance(asm, (list, tuple)) else [asm]):
                continue
            if names and o.Name not in names:
                continue
            if pred and not pred(o):
                continue
            out.append(o.Shape)
        return out

    def bbox(self, asm=None, names=None):
        bb = App.BoundBox()
        for s in self.shapes(asm, names):
            bb.add(s.optimalBoundingBox())
        return bb

    def obj(self, n):
        return self.byname[n]

    def bom(self):
        rows = {}
        for o in self.feats:
            a = o.Zespol.replace("_L", "").replace("_P", "")
            key = (a, o.Typ)
            rows.setdefault(key, [0, []])
            rows[key][0] += len(o.Shape.Solids)
            rows[key][1].append(o.Name)
        items = sorted(rows.items(), key=lambda kv: (ASM_ORDER.index(kv[0][0]), kv[0][1]))
        return [dict(nr=i + 1, asm=k[0], typ=k[1], qty=v[0], names=v[1]) for i, (k, v) in enumerate(items)]


def pick(model, row, prefer="_P"):
    names = row["names"]
    for n in names:
        if n.endswith(prefer):
            return n
    for n in names:
        if not n.endswith("_L"):
            return n
    return names[0]


def scale_fit(sizes_mm, avail_mm, options=(2, 1, 1 / 2, 1 / 2.5, 1 / 4, 1 / 5, 1 / 6, 1 / 8, 1 / 10, 1 / 15, 1 / 20)):
    for k in options:
        if all(s * k <= a for s, a in zip(sizes_mm, avail_mm)):
            return k
    return options[-1]


def ktxt(k):
    if k >= 1:
        return "%d:1" % round(k)
    r = 1 / k
    return "1:%s" % (("%d" % round(r)) if abs(r - round(r)) < 1e-6 else ("%.1f" % r))


def bom_table(sh, rows, x0, y0, rows_per_block, block_w, rh, fs, balloons):
    """Tabela części w blokach kolumnowych."""
    cols = [("Nr", 9), ("Nazwa części", block_w - 9 - 30 - 11), ("Zespół", 30), ("Ilość", 11)]
    nb = math.ceil(len(rows) / rows_per_block)
    for b in range(nb):
        bx = x0 + b * (block_w + 4)
        chunk = rows[b * rows_per_block:(b + 1) * rows_per_block]
        h = rh * (len(chunk) + 1)
        sh.add('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="%s" stroke-width="0.5"/>' % (bx, y0, block_w, h, VIS))
        sh.add('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="#13325c" stroke="none"/>' % (bx, y0, block_w, rh))
        cx = bx
        for (name, w) in cols:
            sh.text(cx + 1.2, y0 + rh - 1.0, name, size=fs, anchor="start", weight="bold")
            cx += w
            if cx < bx + block_w - 0.1:
                sh.line(cx, y0, cx, y0 + h, VIS, 0.2)
        for i, r in enumerate(chunk):
            yy = y0 + rh * (i + 2)
            sh.line(bx, yy - rh, bx + block_w, yy - rh, VIS, 0.12)
            col = DIMC if r["nr"] in balloons else "#b9cde6"
            sh.text(bx + 1.2, yy - 1.0, r["nr"], size=fs, anchor="start", fill=col, weight="bold" if r["nr"] in balloons else "normal")
            nm = r["typ"]
            maxc = int((cols[1][1] - 2) / (fs * 0.52))
            if len(nm) > maxc:
                nm = nm[:maxc - 1] + "."
            sh.text(bx + cols[0][1] + 1.2, yy - 1.0, nm, size=fs, anchor="start", fill=col)
            sh.text(bx + cols[0][1] + cols[1][1] + 1.2, yy - 1.0, ASM_LABEL.get(r["asm"], r["asm"]), size=fs, anchor="start", fill=col)
            sh.text(bx + block_w - 1.5, yy - 1.0, r["qty"], size=fs, anchor="end", fill=col)
    return nb


def place_balloons(sh, view, anchors, margin, r, region=None):
    """anchors: lista (nr, (x,y)). Odnośniki rozmieszczane na obwodzie prostokąta wokół widoku."""
    cx, cy = view.cx, view.cy
    x0, x1 = view.x0 - margin, view.x1 + margin
    y0, y1 = view.y0 - margin, view.y1 + margin
    if region:
        x0, y0 = max(x0, region[0]), max(y0, region[1])
        x1, y1 = min(x1, region[2]), min(y1, region[3])
    per = 2 * (x1 - x0) + 2 * (y1 - y0)

    def to_s(px, py):
        # rzut promienia od środka na prostokąt -> parametr obwodu
        dx, dy = px - cx, py - cy
        if dx == 0 and dy == 0:
            dy = -1
        ts = []
        for (t, edge) in (((x1 - cx) / dx if dx > 0 else 1e9, "R"), ((x0 - cx) / dx if dx < 0 else 1e9, "L"),
                          ((y1 - cy) / dy if dy > 0 else 1e9, "B"), ((y0 - cy) / dy if dy < 0 else 1e9, "T")):
            ts.append((t, edge))
        t, e = min(ts)
        X, Y = cx + dx * t, cy + dy * t
        if e == "T":
            return X - x0
        if e == "R":
            return (x1 - x0) + (Y - y0)
        if e == "B":
            return (x1 - x0) + (y1 - y0) + (x1 - X)
        return 2 * (x1 - x0) + (y1 - y0) + (y1 - Y)

    def from_s(s):
        s %= per
        w, h = x1 - x0, y1 - y0
        if s < w:
            return x0 + s, y0
        s -= w
        if s < h:
            return x1, y0 + s
        s -= h
        if s < w:
            return x1 - s, y1
        s -= w
        return x0, y1 - s

    items = sorted([(to_s(*a), n, a) for n, a in anchors])
    gap = 2 * r + 1.6
    ss = [it[0] for it in items]
    for _ in range(200):
        moved = False
        for i in range(len(ss)):
            j = (i + 1) % len(ss)
            d = (ss[j] - ss[i]) % per
            if d < gap:
                push = (gap - d) / 2 + 0.05
                ss[i] -= push
                ss[j] += push
                moved = True
        if not moved:
            break
    for s, (_, n, a) in zip(ss, items):
        bx, by = from_s(s)
        sh.balloon(a[0], a[1], bx, by, n, r)


def balloon_columns(sh, anchors, xl, xr, ytop, ybot, r, cx):
    """Odnośniki w dwóch kolumnach (lewa/prawa) uporządkowane wg wysokości - linie się nie krzyżują."""
    gap = 2 * r + 1.4
    left = sorted([a for a in anchors if a[1][0] < cx], key=lambda a: a[1][1])
    right = sorted([a for a in anchors if a[1][0] >= cx], key=lambda a: a[1][1])
    for col, x in ((left, xl), (right, xr)):
        n = len(col)
        if not n:
            continue
        ys = [min(max(a[1][1], ytop), ybot) for a in col]
        for i in range(1, n):
            ys[i] = max(ys[i], ys[i - 1] + gap)
        over = ys[-1] - ybot
        if over > 0:
            ys = [y - over for y in ys]
            for i in range(n - 2, -1, -1):
                ys[i] = min(ys[i], ys[i + 1] - gap)
            if ys[0] < ytop:
                sp = (ybot - ytop) / max(n - 1, 1)
                ys = [ytop + i * sp for i in range(n)]
        for (num, (ax, ay)), y in zip(col, ys):
            sh.balloon(ax, ay, x, y, num, r)


# ---------------------------------------------------------------------------
# MASTER BLUEPRINT (A1)
# ---------------------------------------------------------------------------
def master(model):
    log("MASTER: rzuty...")
    allsh = model.shapes()
    k = 1 / 6
    ki = 1 / 4
    HM = 40.0
    vL = View(allsh, (0, 1, 0), (0, 0, 1), k, HM, name="L", label="LEWY BOK")
    vF = View(allsh, (1, 0, 0), (0, 0, 1), k, HM, name="F", label="PRZÓD")
    vR = View(allsh, (0, -1, 0), (0, 0, 1), k, HM, name="R", label="PRAWY BOK")
    vB = View(allsh, (-1, 0, 0), (0, 0, 1), k, HM, name="B", label="TYŁ")
    vT = View(allsh, (0, 0, 1), (0, 1, 0), k, HM, name="T", label="GÓRA")
    vI = View(allsh, (1, -1, 1), (0, 0, 1), ki, None, name="I", label="IZOMETRIA (1,-1,1)")
    log("MASTER: rzuty gotowe")
    sh = Sheet("A1", "Master Blueprint", "%s (izometria %s)" % (ktxt(k), ktxt(ki)), 1, 6, "KOMPAKT-7_MASTER_A1.svg")
    top = 40
    gap = 40
    x = 52
    row_y = top + vL.h / 2
    for v in (vL, vF, vR, vB):
        v.place(x + v.w / 2, row_y)
        x += v.w + gap
    vT.place(52 + vT.w / 2 + 6, vL.y1 + 62 + vT.h / 2)
    vI.place(462, vL.y1 + 40 + vI.h / 2)
    for v in (vL, vF, vR, vB, vT):
        sh.add(v.paths())
        sh.view_label(v, "%s  %s" % (v.label, ktxt(k)), dy=22)
    sh.add(vI.paths())
    sh.text(vI.cx, vI.y0 - 8, "IZOMETRIA - KIERUNEK (1,-1,1)  " + ktxt(ki), size=sh.fl * 0.8, weight="bold")

    bb = model.bbox()
    for v in (vF, vB):
        x0, y0 = v.P(V(0, 0, bb.ZMin))
        sh.axis(x0, v.y1 + 6, x0, v.y0 - 6)
    _, ys = vT.P(V(0, 0, 0))
    sh.axis(vT.x0 - 6, ys, vT.x1 + 6, ys)
    tr = P.track
    zc_road = tr.grouser_h + tr.link_t / 2 + tr.road_rc + tr.clearance + tr.link_t / 2
    zc = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().Center.z
    for v in (vL, vR):
        mx, _ = v.P(V(-60, 0, 0))
        sh.axis(mx, v.P(V(-60, 0, 450))[1] + 4, mx, v.y0 - 6)
        for (xw, zw) in [(tr.sprocket_x, tr.sprocket_z), (tr.idler_x, tr.idler_z)] + [(x_, zc_road) for x_ in tr.road_x]:
            px, py = v.P(V(xw, 232 if v is vL else -232, zw))
            sh.cross(px, py, 3.5)
        a0, ay = v.P(V(-200, 0, zc))
        a1, _ = v.P(V(80, 0, zc))
        sh.axis(min(a0, a1), ay, max(a0, a1), ay)
    # wymiary całkowite i charakterystyczne
    sh.dim((vF.x0, vF.y1), (vF.x1, vF.y1), vF.y1 + 10, bb.YLength, "bbox:ALL:Y")
    sh.dim((vL.x0, vL.y1), (vL.x1, vL.y1), vL.y1 + 10, bb.XLength, "bbox:ALL:X")
    sh.dim((vL.x0, vL.y0), (vL.x0, vL.y1), vL.x0 - 9, bb.ZLength, "bbox:ALL:Z", horiz=False)
    kb = model.obj("Korpus_skrzynia").Shape.optimalBoundingBox()
    p1 = vR.P(V(kb.XMin, kb.YMin, kb.ZMin))
    p2 = vR.P(V(kb.XMax, kb.YMin, kb.ZMin))
    sh.dim(p1, p2, vR.y1 + 10, kb.XLength, "obj:Korpus_skrzynia:X")
    p1 = vR.P(V(kb.XMax, kb.YMin, kb.ZMin))
    p2 = vR.P(V(kb.XMax, kb.YMin, kb.ZMax))
    sh.dim(p1, p2, vR.x1 + 8, kb.ZLength, "obj:Korpus_skrzynia:Z", horiz=False)
    g1 = vR.P(V(kb.XMax, 0, 0))
    sh.dim((g1[0], vR.y1), (g1[0], p1[1]), vR.x1 + 8, kb.ZMin, "obj:Korpus_skrzynia:ZMIN", horiz=False)
    pz = vR.P(V(bb.XMax, 0, zc))
    pg = vR.P(V(bb.XMax, 0, 0))
    sh.dim((vR.x1 - 2, pz[1]), (vR.x1 - 2, pg[1]), vR.x1 + 18, zc, "obj:Pierscien_soczewki_1_L:ZC", horiz=False)
    p1 = vB.P(V(kb.XMin, kb.YMin, kb.ZMin))
    p2 = vB.P(V(kb.XMin, kb.YMax, kb.ZMin))
    sh.dim(p1, p2, vB.y1 + 10, kb.YLength, "obj:Korpus_skrzynia:Y")
    a = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().Center
    b = model.obj("Pierscien_soczewki_1_P").Shape.optimalBoundingBox().Center
    pa, pb = vF.P(a), vF.P(b)
    sh.dim(pa, pb, vF.y0 - 8, abs(a.y - b.y), "dist:Pierscien_soczewki_1_L:Pierscien_soczewki_1_P:Y")
    a = model.obj("Os_kola_podporowego_1_L").Shape.optimalBoundingBox().Center
    b = model.obj("Os_kola_podporowego_1_P").Shape.optimalBoundingBox().Center
    pa, pb = vT.P(a), vT.P(b)
    sh.dim(pa, pb, vT.x1 + 10, abs(a.y - b.y), "dist:Os_kola_podporowego_1_L:Os_kola_podporowego_1_P:Y", horiz=False)
    sh.dim((vT.x0, vT.y0), (vT.x0, vT.y1), vT.x0 - 9, bb.YLength, "bbox:ALL:Y", horiz=False)
    sh.dim((vT.x0, vT.y1), (vT.x1, vT.y1), vT.y1 + 10, bb.XLength, "bbox:ALL:X")

    # tabela części + odnośniki
    rows = model.bom()
    log("BOM pozycji:", len(rows))
    key_typ = ["Skrzynia korpusu", "Klapa komory prasy", "Płyta dociskowa prasy", "Ramka wskaźnika naładowania", "Skrzynka przyłączeniowa",
               "Wzmocnienie narożnika", "Płyta ochronna boczna", "Zderzak przedni", "Obudowa kamery", "Osłona przeciwsłoneczna", "Pierścień soczewki",
               "Mostek modułów optycznych", "Segment masztu 1", "Segment masztu 3", "Wieżyczka obrotowa z wieńcem",
               "Belka ramienia", "Prowadnica liniowa", "Suwak prowadnicy", "Dłoń chwytaka", "Człon palca dystalny", "Cylinder siłownika ramienia",
               "Ogniwo gąsienicy", "Koło napędowe z zębami", "Koło podporowe (para tarcz)", "Koło napinające", "Błotnik / osłona boczna",
               "Sprężyna anteny (helisa)", "Klosz lampy ostrzegawczej", "Obudowa reflektora", "Uchwyt transportowy", "Wspornik barkowy (obudowa)",
               "Tabliczka znamionowa"]
    special = {"Ogniwo gąsienicy": ("Ogniwo_20_P", None), "Koło podporowe (para tarcz)": ("Kolo_podporowe_3_P", -1),
               "Koło napędowe z zębami": ("Kolo_napedowe_P", -1), "Koło napinające": ("Kolo_napinajace_P", -1)}
    anchors = []
    for r in rows:
        if r["typ"] in key_typ and r["nr"] not in [a_[0] for a_ in anchors] and r["typ"] not in [model.obj(n).Typ for n in []]:
            if any(r["typ"] == rr["typ"] and rr["nr"] in [a_[0] for a_ in anchors] for rr in rows):
                continue
            if r["typ"] in special:
                nm, idx = special[r["typ"]]
                shp = model.obj(nm).Shape
                if idx is not None:
                    shp = sorted(shp.Solids, key=lambda q: q.BoundBox.Center.y)[0]
                c = shp.BoundBox.Center
            else:
                c = model.obj(pick(model, r)).Shape.BoundBox.Center
            if r["typ"] == "Skrzynia korpusu":
                c = V(-60, -175, 300)
            if r["typ"] == "Pierścień soczewki":
                c = model.obj("Pierscien_soczewki_2_P").Shape.BoundBox.Center + V(0, 0, 30)
            anchors.append((r["nr"], vI.P(c)))
    balloon_columns(sh, anchors, vI.x0 - 22, vI.x1 + 22, vI.y0 + 4, min(vI.y1 + 6, 576), 4.2, vI.cx)
    bx0 = 678
    bom_table(sh, rows, bx0, 16, 117, 146, 3.55, 2.2, {n for n, _ in anchors})
    # uwagi
    nx, ny = 30, vT.y1 + 40
    sh.text(nx, ny, "UWAGI", size=3.4, anchor="start", weight="bold")
    notes = ["1. Wszystkie wymiary projektowe, mm.",
             "2. Rzuty HLR generowane z modelu KOMPAKT-7.FCStd.",
             "3. Linie ukryte pokazano dla krawędzi dłuższych niż %d mm." % HM,
             "4. Klapa prasy uchylona o %d° (stan serwisowy)." % P.body.hatch_open_deg,
             "5. Ramiona: pochylenie %d°, głowica: pochylenie %d°." % (P.arm.pitch_deg, P.head.tilt_deg),
             "6. Gąsienica: %d ogniw na stronę, podziałka %.1f mm." % (
                 int(model.doc.getObject("Parametry").get("track_links_per_side")), model.doc.getObject("Parametry").get("track_pitch_real")),
             "7. Odnośniki wskazują pozycje główne; numeracja wg tabeli części.",
             "8. Prawa gąsienica i prawe ramię - odbicie lustrzane (XZ)."]
    for i, t in enumerate(notes):
        sh.text(nx, ny + 6 + i * 5.0, t, size=2.7, anchor="start", fill="#b9cde6")
    # legenda linii
    lx, ly = nx, ny + 6 + len(notes) * 5.0 + 6
    sh.text(lx, ly, "OZNACZENIA", size=3.4, anchor="start", weight="bold")
    items = [("vis", "krawędź widoczna 0.35"), ("hid", "krawędź niewidoczna"), ("ax", "oś / oś symetrii"), ("dim", "wymiar projektowy [mm]")]
    for i, (t, lab) in enumerate(items):
        yy = ly + 6 + i * 5
        if t == "vis":
            sh.line(lx, yy - 1, lx + 14, yy - 1, VIS, 0.35)
        elif t == "hid":
            sh.line(lx, yy - 1, lx + 14, yy - 1, HID, 0.25, "1.6 0.9")
        elif t == "ax":
            sh.axis(lx, yy - 1, lx + 14, yy - 1)
        else:
            sh.line(lx, yy - 1, lx + 14, yy - 1, DIMC, 0.18)
            sh.arrowhead(lx, yy - 1, -1, 0)
            sh.arrowhead(lx + 14, yy - 1, 1, 0)
        sh.text(lx + 18, yy, lab, size=2.7, anchor="start", fill="#b9cde6")
    sh.title_block("Master Blueprint - widoki ogólne")
    return sh.save()


def hatch_section(sh, view, wires):
    ds = []
    for w_ in wires:
        try:
            pts = w_.discretize(Deflection=0.05)
        except Exception:
            continue
        pp = [view.P(p) for p in pts]
        ds.append("M%.2f %.2f" % pp[0] + "".join("L%.2f %.2f" % q for q in pp[1:]) + "Z")
    if ds:
        sh.add('<path d="%s" fill="url(#hatch)" fill-rule="evenodd" stroke="%s" stroke-width="0.35"/>' % (" ".join(ds), VIS))


def mini_bom(sh, model, asm, x0, y0, max_rows, w=170, rh=3.9, fs=2.2):
    rows = [r for r in model.bom() if r["asm"] == asm]
    sh.text(x0, y0 - 2, "WYKAZ CZĘŚCI ZESPOŁU (numeracja wg arkusza 1)", size=2.6, anchor="start", weight="bold")
    if len(rows) > max_rows:
        per = math.ceil(len(rows) / 2)
        bw = (w - 4) / 2
        bom_table(sh, rows, x0, y0, per, bw, rh, fs * 0.92, set())
    else:
        bom_table(sh, rows, x0, y0, max_rows, w, rh, fs, set())


# ---------------------------------------------------------------------------
# ARKUSZE SZCZEGÓŁOWE (A3)
# ---------------------------------------------------------------------------
def sheet_head(model):
    asm = "Glowica"
    shp = model.shapes(asm)
    bb = model.bbox(asm)
    k = 1 / 5
    vF = View(shp, (1, 0, 0), (0, 0, 1), k, 6.0, label="PRZÓD")
    vS = View(shp, (0, -1, 0), (0, 0, 1), k, 6.0, label="BOK PRAWY")
    vT = View(shp, (0, 0, 1), (0, 1, 0), k, 6.0, label="GÓRA")
    vI = View(shp, (1, -1, 1), (0, 0, 1), k, None, label="IZOMETRIA")
    # przekrój A-A modułu kamery L płaszczyzną przez oś (XZ)
    piv = model.obj("Sworzen_pochylenia").Shape.optimalBoundingBox().Center
    untilt = App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), -P.head.tilt_deg), piv)
    cam = []
    for n in model.byname:
        if n.endswith("_L") and any(n.startswith(p) for p in ("Obudowa_kamery", "Pierscien_soczewki", "Soczewka", "Element_optyczny", "Przeslona", "Oslona_przeciw", "Pokrywa_tylna", "Wkrety_czola", "Emiter", "Obejmy_kamery")):
            c_ = model.obj(n).Shape.copy()
            c_.transformShape(untilt.toMatrix())
            cam.append(c_)
    axis_c0 = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().Center
    axis_c = untilt.multVec(axis_c0)
    cutter = Part.makeBox(600, 300, 600, V(axis_c.x - 300, axis_c.y, axis_c.z - 300))
    sec = [s.common(cutter) for s in cam]
    sec = [s for s in sec if s.Volume > 1e-3]
    cuts2d = []
    for s_ in cam:
        for w_ in s_.slice(V(0, 1, 0), axis_c.y):
            cuts2d.append(w_)
    k2 = 1 / 2
    vD = View(sec, (0, -1, 0), (0, 0, 1), k2, 0.5, label="PRZEKRÓJ A-A")
    sh = Sheet("A3", "Głowica optyczna", ktxt(k), 2, 6, "KOMPAKT-7_A3_1_Glowica.svg")
    vF.place(60 + vF.w / 2, 30 + vF.h / 2)
    vS.place(vF.x1 + 30 + vS.w / 2, vF.cy)
    vT.place(vS.cx, vS.y1 + 28 + vT.h / 2)
    vI.place(vF.cx + 6, vF.y1 + 30 + vI.h / 2)
    vD.place(318, 75)
    hatch_section(sh, vD, cuts2d)
    for v, lab, dy in ((vF, "PRZÓD " + ktxt(k), 14), (vS, "BOK PRAWY " + ktxt(k), 12), (vT, "GÓRA " + ktxt(k), 12), (vI, "IZOMETRIA " + ktxt(k), 7), (vD, "PRZEKRÓJ A-A " + ktxt(k2) + " (pochylenie zniesione)", 13)):
        sh.add(v.paths())
        sh.view_label(v, lab, dy=dy)
    # oznaczenie płaszczyzny przekroju na widoku z góry
    pa = vT.P(V(axis_c0.x - 80, axis_c0.y, 0))
    pb = vT.P(V(axis_c0.x + 75, axis_c0.y, 0))
    sh.line(pa[0] - 4, pa[1], pb[0] + 4, pb[1], "#ffcc55", 0.35, "6 1.5 1 1.5")
    sh.text(pa[0] - 6, pa[1] + 1, "A", size=3.2, anchor="end", weight="bold", fill="#ffcc55")
    sh.text(pb[0] + 6, pb[1] + 1, "A", size=3.2, anchor="start", weight="bold", fill="#ffcc55")
    # osie
    cxs, _ = vF.P(V(0, 0, 0))
    sh.axis(cxs, vF.y0 - 4, cxs, vF.y1 + 4)
    for nm in ("Pierscien_soczewki_1_L", "Pierscien_soczewki_1_P"):
        c = model.obj(nm).Shape.optimalBoundingBox().Center
        x, y = vF.P(c)
        sh.cross(x, y, 12)
    c = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().Center
    x0, y0 = vS.P(V(c.x - 70, 0, c.z))
    x1, y1 = vS.P(V(c.x + 70, 0, c.z))
    sh.axis(x0, y0, x1, y1 + (y1 - y0))
    mx, _ = vS.P(V(-60, 0, 0))
    sh.axis(mx, vS.y1 + 3, mx, vS.y0 - 3)
    d0, dy0 = vD.P(V(axis_c.x - 75, 0, axis_c.z))
    d1, _ = vD.P(V(axis_c.x + 70, 0, axis_c.z))
    sh.axis(d0, dy0, d1, dy0)
    # wymiary
    sh.dim((vF.x0, vF.y1), (vF.x1, vF.y1), vF.y1 + 7, bb.YLength, "bbox:Glowica:Y")
    sh.dim((vS.x1, vS.y0), (vS.x1, vS.y1), vS.x1 + 8, bb.ZLength, "bbox:Glowica:Z", horiz=False)
    a = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().Center
    b = model.obj("Pierscien_soczewki_1_P").Shape.optimalBoundingBox().Center
    sh.dim(vF.P(a), vF.P(b), vF.y0 - 6, abs(a.y - b.y), "dist:Pierscien_soczewki_1_L:Pierscien_soczewki_1_P:Y")
    for i, nm in enumerate(("Maszt_segment_1", "Maszt_segment_2", "Maszt_segment_3")):
        o = model.obj(nm).Shape.optimalBoundingBox()
        p1 = vS.P(V(o.XMin, 0, o.ZMin))
        p2 = vS.P(V(o.XMin, 0, o.ZMax))
        sh.dim(p1, p2, vS.x0 - 6 - 7 * i, o.ZLength, "obj:%s:Z" % nm, horiz=False)
    sh.dim((vT.x0, vT.y1), (vT.x1, vT.y1), vT.y1 + 7, bb.XLength, "bbox:Glowica:X")
    o = model.obj("Pierscien_soczewki_1_L").Shape.copy()
    o.transformShape(untilt.toMatrix())
    o = o.optimalBoundingBox()
    p1 = vD.P(V(o.XMax, 0, o.ZMin))
    p2 = vD.P(V(o.XMax, 0, o.ZMax))
    dy_ = model.obj("Pierscien_soczewki_1_L").Shape.optimalBoundingBox().YLength
    sh.dim(p1, p2, vD.x1 + 8, dy_, "obj:Pierscien_soczewki_1_L:Y", horiz=False, txt="Ø%d" % round(dy_))
    o = model.obj("Oslona_przeciwsloneczna_L").Shape.optimalBoundingBox()
    hb = model.obj("Obudowa_kamery_L").Shape.optimalBoundingBox()
    p1 = vD.P(V(hb.XMin, 0, hb.ZMin))
    p2 = vD.P(V(o.XMax, 0, hb.ZMin))
    o2 = model.obj("Soczewka_wklesla_L").Shape.copy()
    o2.transformShape(untilt.toMatrix())
    o2 = o2.optimalBoundingBox()
    p3 = vD.P(V(o2.XMax, 0, o2.ZMin))
    p4 = vD.P(V(o2.XMax, 0, o2.ZMax))
    dl_ = model.obj("Soczewka_wklesla_L").Shape.optimalBoundingBox().YLength
    sh.dim(p3, p4, p4[0] + 4, dl_, "obj:Soczewka_wklesla_L:Y", horiz=False, txt="Ø%d" % round(dl_))
    t = ["Moduł optyczny: obudowa Ø%d, 3 pierścienie soczewek Ø%d/%d/%d," % (2 * P.head.cam_r, *[2 * r for r in P.head.lens_rings]),
         "soczewka wklęsła Ø44, element optyczny wewnętrzny, przesłona.",
         "Maszt teleskopowy 3-segmentowy, obrotnica z wieńcem 40 z.",
         "Przegub pochylenia: sworzeń Ø12, pochylenie robocze %d°." % P.head.tilt_deg]
    for i, s_ in enumerate(t):
        sh.text(232, 138 + i * 4.2, s_, size=2.4, anchor="start", fill="#b9cde6")
    mini_bom(sh, model, "Glowica", 232, 162, 16, w=178, rh=3.6)
    sh.title_block("Arkusz 1 - Głowica optyczna")
    return sh.save()


def sheet_body(model):
    asm = "Korpus"
    shp = model.shapes(asm)
    bb = model.bbox(asm)
    k = 1 / 5
    vF = View(shp, (1, 0, 0), (0, 0, 1), k, 10.0, label="PRZÓD")
    vS = View(shp, (0, 1, 0), (0, 0, 1), k, 10.0, label="BOK LEWY")
    vT = View(shp, (0, 0, 1), (0, 1, 0), k, 10.0, label="GÓRA")
    vI = View(shp, (1, -1, 1), (0, 0, 1), k, None, label="IZOMETRIA")
    # detal B: zawias klapy prasy (widok z boku, wycinek)
    hz = P.body.z0 + 32
    hx = P.body.L / 2 + 10
    region = Part.makeBox(90, 60, 90, V(hx - 45, 100, hz - 40))
    det = [o.Shape for o in model.feats if o.Zespol == asm and o.Shape.BoundBox.intersect(region.BoundBox)]
    k2 = 1.0
    vD = View(det, (0, 1, 0), (0, 0, 1), k2, 2.0, label="DETAL B")
    sh = Sheet("A3", "Korpus / prasa", ktxt(k), 3, 6, "KOMPAKT-7_A3_2_Korpus.svg")
    vF.place(48 + vF.w / 2, 32 + vF.h / 2)
    vS.place(vF.x1 + 32 + vS.w / 2, vF.cy)
    vT.place(vS.cx, vS.y1 + 30 + vT.h / 2)
    vI.place(vF.cx + 4, vF.y1 + 40 + vI.h / 2)
    cx_, cy_ = vD.P(V(hx, 120, hz))
    vD.place(vD.cx + (330 - cx_), vD.cy + (88 - cy_))
    rect = (330 - 42, 88 - 38, 330 + 42, 88 + 38)
    for v, lab, dy in ((vF, "PRZÓD " + ktxt(k), 13), (vS, "BOK LEWY " + ktxt(k), 13), (vT, "GÓRA " + ktxt(k), 13), (vI, "IZOMETRIA " + ktxt(k), 7)):
        sh.add(v.paths())
        sh.view_label(v, lab, dy=dy)
    sh.add(vD.paths(clip=rect))
    sh.add('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="%s" stroke-width="0.35" stroke-dasharray="3 1.2"/>' % (rect[0], rect[1], rect[2] - rect[0], rect[3] - rect[1], AXC))
    sh.text(330, rect[3] + 6, "DETAL B - ZAWIAS KLAPY PRASY " + ktxt(k2), size=3.0, weight="bold")
    # znacznik detalu na widoku z boku
    bx_, by_ = vS.P(V(hx, 0, hz))
    sh.add('<circle cx="%.2f" cy="%.2f" r="5" fill="none" stroke="#ffcc55" stroke-width="0.35" stroke-dasharray="2 1"/>' % (bx_, by_))
    sh.text(bx_ + 7, by_ + 6, "B", size=3.2, weight="bold", fill="#ffcc55")
    ax_, ay_ = vD.P(V(hx, 0, hz))
    sh.cross(ax_, ay_, 10)
    # osie symetrii
    x, _ = vF.P(V(0, 0, 0))
    sh.axis(x, vF.y0 - 4, x, vF.y1 + 4)
    _, y = vT.P(V(0, 0, 0))
    sh.axis(vT.x0 - 4, y, vT.x1 + 4, y)
    kb = model.obj("Korpus_skrzynia").Shape.optimalBoundingBox()
    sh.dim(vF.P(V(0, kb.YMax, kb.ZMin)), vF.P(V(0, kb.YMin, kb.ZMin)), vF.y1 + 8, kb.YLength, "obj:Korpus_skrzynia:Y")
    sh.dim(vF.P(V(0, kb.YMax, kb.ZMin)), vF.P(V(0, kb.YMax, kb.ZMax)), vF.x0 - 8, kb.ZLength, "obj:Korpus_skrzynia:Z", horiz=False)
    sh.dim(vS.P(V(kb.XMax, 0, kb.ZMin)), vS.P(V(kb.XMin, 0, kb.ZMin)), vS.y1 + 8, kb.XLength, "obj:Korpus_skrzynia:X")
    p1 = vS.P(V(kb.XMin, 0, 0))
    p2 = vS.P(V(kb.XMin, 0, kb.ZMin))
    sh.dim(p1, p2, vS.x1 + 8, kb.ZMin, "obj:Korpus_skrzynia:ZMIN", horiz=False)
    hb = model.obj("Klapa_prasy").Shape.optimalBoundingBox()
    sh.dim(vF.P(V(0, hb.YMax, hb.ZMax)), vF.P(V(0, hb.YMin, hb.ZMax)), vF.y0 - 6, hb.YLength, "obj:Klapa_prasy:Y")
    sh.dim((vS.x0, vS.y0), (vS.x1, vS.y0), vS.y0 - 6, bb.XLength, "bbox:Korpus:X")
    pin = model.obj("Sworzen_zawiasu_klapy").Shape.optimalBoundingBox()
    d = model.obj("Zawias_klapy_staly").Shape.optimalBoundingBox()
    p1 = vD.P(V(hx, 0, d.ZMin))
    p2 = vD.P(V(hx, 0, hz))
    sh.dim(vD.P(V(d.XMin, 0, d.ZMin)), vD.P(V(d.XMax, 0, d.ZMin)), rect[3] - 4, d.XLength, "obj:Zawias_klapy_staly:X")
    t = ["Skrzynia %dx%dx%d, zaokrąglenia R%d/R%d," % (P.body.L, P.body.W, P.body.H, P.body.edge_r, P.body.top_edge_r),
         "rowki podziału blach 1x1, wgniecenia eksploatacyjne.",
         "Komora prasy %dx%dx%d, płyta dociskowa" % (P.body.chamber_depth, P.body.chamber_w, P.body.chamber_h),
         "na 4 prowadnicach Ø14, tłoczysko Ø44.",
         "Klapa przednia: zawias 5-segmentowy, sworzeń Ø7,",
         "uchylenie %d°. Klapa tylna: 2 zawiasy pionowe." % P.body.hatch_open_deg,
         "Lewy bok: panel serwisowy, kratka 9 lamel, wnęka",
         "z widoczną konstrukcją wewnętrzną i modułami baterii."]
    for i, s_ in enumerate(t):
        sh.text(282, 160 + i * 4.2, s_, size=2.4, anchor="start", fill="#b9cde6")
    sh.title_block("Arkusz 2 - Korpus / prasa")
    return sh.save()


def sheet_track(model):
    asm = "Gasienica_L"
    shp = model.shapes(asm)
    bb = model.bbox(asm)
    k = 1 / 5
    vS = View(shp, (0, 1, 0), (0, 0, 1), k, 6.0, label="BOK")
    vT = View(shp, (0, 0, 1), (0, 1, 0), k, 25.0, label="GÓRA")
    vF = View(shp, (1, 0, 0), (0, 0, 1), k, 6.0, label="PRZÓD")
    vI = View(shp, (1, 1, 0.8), (0, 0, 1), k, None, label="IZOMETRIA")
    link = model.obj("Ogniwo_01_L").Shape
    k2 = 1.0
    vD1 = View([link], (0, 1, 0), (0, 0, 1), k2, 0.5, label="OGNIWO - BOK")
    vD2 = View([link], (0, 0, 1), (1, 0, 0), k2, 0.5, label="OGNIWO - GÓRA")
    vD3 = View([link], (1, -1, 1), (0, 0, 1), k2, None, label="OGNIWO - IZO")
    sh = Sheet("A3", "Gąsienica", ktxt(k), 4, 6, "KOMPAKT-7_A3_3_Gasienica.svg")
    vS.place(40 + vS.w / 2, 35 + vS.h / 2)
    vT.place(vS.cx, vS.y1 + 36 + vT.h / 2)
    vF.place(vS.x1 + 30 + vF.w / 2, vS.cy)
    vI.place(vF.x1 + 24 + vI.w / 2, vS.cy + 4)
    vD1.place(250, 143)
    vD2.place(270, 200)
    vD3.place(355, 160)
    for v, lab, dy in ((vS, "BOK (gąsienica lewa) " + ktxt(k), 14), (vT, "GÓRA " + ktxt(k), 12), (vF, "PRZÓD " + ktxt(k), 14), (vI, "IZOMETRIA " + ktxt(k), 7),
                       (vD1, "DETAL C - OGNIWO, BOK " + ktxt(k2), 9), (vD2, "OGNIWO, GÓRA " + ktxt(k2), 12), (vD3, "OGNIWO, IZOMETRIA " + ktxt(k2), 10)):
        sh.add(v.paths())
        sh.view_label(v, lab, dy=dy)
    tr = P.track
    zc_road = tr.grouser_h + tr.link_t + tr.road_rc + tr.clearance
    for (xw, zw) in [(tr.sprocket_x, tr.sprocket_z), (tr.idler_x, tr.idler_z)] + [(x_, zc_road) for x_ in tr.road_x]:
        x, y = vS.P(V(xw, 0, zw))
        sh.cross(x, y, 5)
    x, y = vS.P(V(0, 0, 0))
    sh.dim((vS.x0, vS.y1), (vS.x1, vS.y1), vS.y1 + 8, bb.XLength, "bbox:Gasienica_L:X")
    sh.dim((vS.x0, vS.y0), (vS.x0, vS.y1), vS.x0 - 6, bb.ZLength, "bbox:Gasienica_L:Z", horiz=False)
    a = model.obj("Wal_napedowy_L").Shape.optimalBoundingBox().Center
    b = model.obj("Os_kola_napinajacego_L").Shape.optimalBoundingBox().Center
    pa, pb = vS.P(a), vS.P(b)
    sh.dim(pa, pb, vS.y0 - 6, abs(a.x - b.x), "dist:Wal_napedowy_L:Os_kola_napinajacego_L:X")
    for i in range(3):
        a = model.obj("Os_kola_podporowego_%d_L" % (i + 1)).Shape.optimalBoundingBox().Center
        b = model.obj("Os_kola_podporowego_%d_L" % (i + 2)).Shape.optimalBoundingBox().Center
        sh.dim(vS.P(a), vS.P(b), vS.y1 - 2, abs(a.x - b.x), "dist:Os_kola_podporowego_%d_L:Os_kola_podporowego_%d_L:X" % (i + 1, i + 2))
    w = model.obj("Kolo_podporowe_1_L").Shape.optimalBoundingBox()
    o = model.obj("Ogniwo_02_L").Shape.optimalBoundingBox()
    sh.dim(vF.P(V(0, o.YMax, o.ZMin)), vF.P(V(0, o.YMin, o.ZMin)), vF.y1 + 8, o.YLength, "obj:Ogniwo_02_L:Y")
    sh.dim(vF.P(V(0, bb.YMax, bb.ZMax)), vF.P(V(0, bb.YMin, bb.ZMax)), vF.y0 - 6, bb.YLength, "bbox:Gasienica_L:Y")
    a = model.obj("Ogniwo_01_L").Shape.optimalBoundingBox()
    b = model.obj("Ogniwo_02_L").Shape.optimalBoundingBox()
    pitch = abs(b.Center.x - a.Center.x)
    lb = link.optimalBoundingBox()
    sh.dim(vD1.P(V(lb.XMin, 0, lb.ZMin)), vD1.P(V(lb.XMax, 0, lb.ZMin)), vD1.y1 + 5, lb.XLength, "obj:Ogniwo_01_L:X")
    sh.dim(vD1.P(V(lb.XMax, 0, lb.ZMin)), vD1.P(V(lb.XMax, 0, lb.ZMax)), vD1.x1 + 6, lb.ZLength, "obj:Ogniwo_01_L:Z", horiz=False)
    sh.dim(vD2.P(V(lb.XMin, lb.YMin, 0)), vD2.P(V(lb.XMin, lb.YMax, 0)), vD2.y0 - 5, lb.YLength, "obj:Ogniwo_01_L:Y")
    mini_bom(sh, model, "Gasienica", 30, 168, 12, w=176, rh=3.55)
    sh.text(225, 235, "Podziałka ogniw p = %.2f mm (cięciwa), %d ogniw na stronę, obwód ścieżki %.0f mm." % (
        model.doc.getObject("Parametry").get("track_pitch_real"), model.doc.getObject("Parametry").get("track_links_per_side"),
        model.doc.getObject("Parametry").get("track_perimeter")), size=2.4, anchor="start", fill="#b9cde6")
    sh.text(225, 239.2, "Koła podwójne z przelotem zęba prowadzącego, rama trapezowa z offsetu ścieżki.", size=2.4, anchor="start", fill="#b9cde6")
    sh.title_block("Arkusz 3 - Gąsienica (L, P lustrzana)")
    return sh.save(), pitch


def arm_pre():
    a = P.arm
    yc = P.body.W / 2 + a.shoulder_y_off
    c = V(a.shoulder_x, yc, a.shoulder_z)
    # cofnięcie pochylenia: układ ramienia (belka poziomo)
    return App.Placement(V(0, 0, 0), App.Rotation(V(0, 1, 0), a.pitch_deg), c)


def sheet_arm(model):
    asm = "Ramie_L"
    shp = model.shapes(asm, pred=lambda o: o.Ruchoma)
    pre = arm_pre()
    k = 1 / 4
    vS = View(shp, (0, 1, 0), (0, 0, 1), k, 6.0, pre=pre, label="BOK")
    vT = View(shp, (0, 0, 1), (0, 1, 0), k, 6.0, pre=pre, label="GÓRA")
    vF = View(shp, (1, 0, 0), (0, 0, 1), k, 6.0, pre=pre, label="PRZÓD")
    vI = View(model.shapes(asm), (1, 1, 0.9), (0, 0, 1), 1 / 5, None, label="IZOMETRIA")
    fin = [model.obj(n).Shape for n in ("Palec_1_czlon_1_L", "Palec_1_czlon_2_L", "Palec_1_os_1_L", "Palec_1_os_2_L")]
    k2 = 1.0
    vD = View(fin, (0, 1, 0), (0, 0, 1), k2, 0.5, pre=pre, label="DETAL D")
    sh = Sheet("A3", "Ramię", ktxt(k), 5, 6, "KOMPAKT-7_A3_4_Ramie.svg")
    vS.place(40 + vS.w / 2, 42 + vS.h / 2)
    vT.place(vS.cx, vS.y1 + 32 + vT.h / 2)
    vF.place(vS.x1 + 30 + vF.w / 2, vS.cy)
    vI.place(80, 215)
    vD.place(330, 70)
    for v, lab, dy in ((vS, "BOK (w układzie ramienia) " + ktxt(k), 14), (vT, "GÓRA " + ktxt(k), 12), (vF, "PRZÓD " + ktxt(k), 14),
                       (vI, "IZOMETRIA (z jarzmem) 1:5", 6), (vD, "DETAL D - PRZEGUBY PALCA " + ktxt(k2), 9)):
        sh.add(v.paths())
        sh.view_label(v, lab, dy=dy)
    bm = model.obj("Belka_ramienia_L").Shape.copy()
    bm.transformShape(pre.toMatrix())
    b = bm.optimalBoundingBox()
    sh.dim(vS.P(pre.inverse().multVec(V(b.XMin, b.Center.y, b.ZMax))), vS.P(pre.inverse().multVec(V(b.XMax, b.Center.y, b.ZMax))), vS.y0 - 8, b.XLength, "arm:Belka_ramienia_L:X")
    q1 = vS.P(pre.inverse().multVec(V(b.XMin + 60, b.Center.y, b.ZMin)))
    q2 = vS.P(pre.inverse().multVec(V(b.XMin + 60, b.Center.y, b.ZMax)))
    sh.dim(q1, q2, q1[0], b.ZLength, "arm:Belka_ramienia_L:Z", horiz=False)
    al = model.shapes(asm, pred=lambda o: o.Ruchoma)
    tot = App.BoundBox()
    for s_ in al:
        c_ = s_.copy()
        c_.transformShape(pre.toMatrix())
        tot.add(c_.optimalBoundingBox())
    sh.dim((vS.x0, vS.y1), (vS.x1, vS.y1), vS.y1 + 8, tot.XLength, "armall:Ramie_L:X")
    rl = model.obj("Prowadnica_liniowa_L").Shape.copy()
    rl.transformShape(pre.toMatrix())
    r = rl.optimalBoundingBox()
    sh.dim(vT.P(pre.inverse().multVec(V(r.XMin, r.YMax, 0))), vT.P(pre.inverse().multVec(V(r.XMax, r.YMax, 0))), vT.y0 - 5, r.XLength, "arm:Prowadnica_liniowa_L:X")
    sh.dim((vF.x0, vF.y1), (vF.x1, vF.y1), vF.y1 + 8, tot.YLength, "armall:Ramie_L:Y")
    # oś barku i nadgarstka
    c = V(P.arm.shoulder_x, P.body.W / 2 + P.arm.shoulder_y_off, P.arm.shoulder_z)
    x, y = vS.P(c)
    sh.cross(x, y, 9)
    x2, _ = vS.P(pre.inverse().multVec(V(b.XMax + 120, c.y, c.z)))
    sh.axis(x - 12, y, x2, y)
    p1 = model.obj("Palec_1_os_1_L").Shape.optimalBoundingBox().Center
    p2 = model.obj("Palec_1_os_2_L").Shape.optimalBoundingBox().Center
    for pp in (p1, p2):
        xx, yy = vD.P(pp)
        sh.cross(xx, yy, 6)
    q1 = pre.multVec(p1)
    q2 = pre.multVec(p2)
    L1 = (q2 - q1).Length
    sh.dim(vD.P(p1), vD.P(p2), vD.y0 - 4, L1, "val:%d" % round(P.arm.finger_l1), txt="%d" % round(L1))
    sh.text(250, 128, "Palec dwuczłonowy: człon %d + %d, osie Ø7, rozwarcie %d°, zgięcie %d°." % (P.arm.finger_l1, P.arm.finger_l2, P.arm.finger_open_deg, P.arm.finger_curl_deg), size=2.4, anchor="start", fill="#b9cde6")
    sh.text(250, 132.2, "Chwytak trójpalczasty (120°), prowadnica liniowa z suwakiem, siłownik pod belką.", size=2.4, anchor="start", fill="#b9cde6")
    sh.text(250, 136.4, "Ramię prawe - odbicie lustrzane względem płaszczyzny XZ.", size=2.4, anchor="start", fill="#b9cde6")
    mini_bom(sh, model, "Ramie", 160, 152, 13, w=240, rh=3.55)
    sh.title_block("Arkusz 4 - Ramię (L, P lustrzane)")
    return sh.save()


# ---------------------------------------------------------------------------
# WIDOK ROZSTRZELONY (A2)
# ---------------------------------------------------------------------------
EXPLODE = {"Korpus": V(0, 0, 0), "Glowica": V(-40, 0, 340), "Ramie_L": V(260, 300, 140), "Ramie_P": V(300, -330, 60),
           "Gasienica_L": V(-60, 330, -170), "Gasienica_P": V(-60, -360, -190), "Detale": V(0, 0, 0)}
MOUNTS = {"Glowica": [V(-60, 0, 454)], "Ramie_L": [V(95, 181, 375)], "Ramie_P": [V(95, -181, 375)],
          "Gasienica_L": [V(-90, 175, 112), V(90, 175, 112)], "Gasienica_P": [V(-90, -175, 112), V(90, -175, 112)]}
DETAIL_EXPL = {"Antena": V(0, 0, 200), "Kogut": V(0, 0, 120), "Uchwyty": V(0, 0, 80), "Reflektory": V(110, 0, 0), "Zaczep": V(-110, 0, 0), "Sworzen_zaczepu": V(-110, 0, 0), "Sruby_zaczepu": V(-110, 0, 0)}


def exploded(model):
    shapes = []
    for o in model.feats:
        off = V(EXPLODE[o.Zespol])
        if o.Zespol == "Detale":
            for k_, v_ in DETAIL_EXPL.items():
                if o.Name.startswith(k_):
                    off = V(v_)
        s = o.Shape.copy()
        s.translate(off)
        shapes.append(s)
    probe = View(shapes, (1, -1, 0.9), (0, 0, 1), 1.0, None)
    k = scale_fit((probe.w, probe.h), (420, 330), options=(1 / 4, 1 / 5, 1 / 6, 1 / 8, 1 / 10))
    vI = probe
    vI.k = k
    vI.w, vI.h = probe.w * k, probe.h * k
    sh = Sheet("A2", "Widok rozstrzelony", ktxt(k), 6, 6, "KOMPAKT-7_A2_Rozstrzelony.svg", folder=EX)
    sh.fs = 3.0
    sh.fl = 4.2
    vI.place(255, 210)
    sh.add(vI.paths())
    sh.text(vI.cx, 24, "WIDOK ROZSTRZELONY - IZOMETRIA " + ktxt(k), size=4.0, weight="bold")
    # linie montażowe
    for asm, pts in MOUNTS.items():
        for p in pts:
            a = vI.P(p)
            b = vI.P(p + EXPLODE[asm])
            sh.line(a[0], a[1], b[0], b[1], "#ffcc55", 0.3, "5 1.4 1 1.4")
            sh.add('<circle cx="%.2f" cy="%.2f" r="1.1" fill="none" stroke="#ffcc55" stroke-width="0.3"/>' % a)
    for k_, v_ in DETAIL_EXPL.items():
        if k_ in ("Antena", "Kogut", "Reflektory"):
            o = [x for x in model.feats if x.Name.startswith(k_)][0]
            c = o.Shape.optimalBoundingBox().Center
            a = vI.P(c)
            b = vI.P(c + v_)
            sh.line(a[0], a[1], b[0], b[1], "#ffcc55", 0.3, "5 1.4 1 1.4")
    # numery pozycji zespołów
    asm_items = [(1, "Korpus", "Korpus_skrzynia", "Korpus / prasa"), (2, "Glowica", "Obudowa_kamery_P", "Głowica optyczna"),
                 (3, "Ramie_L", "Belka_ramienia_L", "Ramię lewe"), (4, "Ramie_P", "Belka_ramienia_P", "Ramię prawe"),
                 (5, "Gasienica_L", "Blotnik_oslona_L", "Gąsienica lewa"), (6, "Gasienica_P", "Blotnik_oslona_P", "Gąsienica prawa"),
                 (7, "Detale", "Antena_pret", "Antena"), (8, "Detale", "Kogut_klosz", "Lampa ostrzegawcza"),
                 (9, "Detale", "Reflektory_obudowy", "Reflektory"), (10, "Detale", "Zaczep_holowniczy", "Zaczep holowniczy"),
                 (11, "Glowica", "Maszt_segment_2", "Maszt teleskopowy"), (12, "Gasienica_P", "Kolo_napedowe_P", "Koło napędowe"),
                 (13, "Korpus", "Klapa_prasy", "Klapa prasy"), (14, "Ramie_P", "Dlon_chwytaka_P", "Chwytak")]
    anchors = []
    for n, asm, nm, _ in asm_items:
        o = model.obj(nm)
        off = V(EXPLODE[asm])
        if asm == "Detale":
            for k_, v_ in DETAIL_EXPL.items():
                if nm.startswith(k_):
                    off = V(v_)
        c = o.Shape.optimalBoundingBox().Center + off
        if nm == "Korpus_skrzynia":
            c = V(-100, -175, 280)
        anchors.append((n, vI.P(c)))
    balloon_columns(sh, anchors, vI.x0 - 14, vI.x1 + 14, 34, 395, 4.5, vI.cx)
    # legenda
    x0, y0 = 476, 22
    sh.text(x0, y0, "ZESPOŁY I POZYCJE", size=3.4, anchor="start", weight="bold")
    for i, (n, asm, nm, lab) in enumerate(asm_items):
        yy = y0 + 7 + i * 6.2
        sh.add('<circle cx="%.2f" cy="%.2f" r="2.6" fill="%s" stroke="%s" stroke-width="0.3"/>' % (x0 + 3, yy - 1, BG, DIMC))
        sh.text(x0 + 3, yy, n, size=2.6, weight="bold")
        sh.text(x0 + 8, yy, lab, size=2.8, anchor="start")
        cnt = len([o for o in model.feats if o.Zespol == asm]) if n <= 6 else 1
    yy = y0 + 7 + len(asm_items) * 6.2 + 6
    sh.line(x0, yy - 3, x0 + 10, yy - 3, "#ffcc55", 0.3, "5 1.4 1 1.4")
    sh.text(x0 + 12, yy - 2, "linia montażu (kierunek rozsunięcia)", size=2.6, anchor="start")
    for i, (asm, v) in enumerate([("Głowica", EXPLODE["Glowica"]), ("Ramiona", EXPLODE["Ramie_L"]), ("Gąsienice", EXPLODE["Gasienica_L"])]):
        sh.text(x0, yy + 6 + i * 4.6, "%s: przesunięcie [%d, ±%d, %d] mm" % (asm, v.x, abs(v.y), v.z), size=2.5, anchor="start", fill="#b9cde6")
    sh.title_block("Widok rozstrzelony zespołów")
    return sh.save()


def main(which):
    m = Model()
    out = []
    if "master" in which:
        out.append(master(m))
    if "head" in which:
        out.append(sheet_head(m))
    if "body" in which:
        out.append(sheet_body(m))
    if "track" in which:
        out.append(sheet_track(m)[0])
    if "arm" in which:
        out.append(sheet_arm(m))
    if "exploded" in which:
        out.append(exploded(m))
    return out


ARGS = [a for a in sys.argv[1:] if not a.endswith(".py")] or os.environ.get("K7_SHEETS", "master,head,body,track,arm,exploded").split(",")
if not getattr(App, "_K7_DRAW", False):
    App._K7_DRAW = True
    main(ARGS)
