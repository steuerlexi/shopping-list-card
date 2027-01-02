#!/usr/bin/env python3
"""Erzeugt die fehlenden Artikel-Flaticons (Batch 2027-01-02, 56 Dateien).

Stil: flache Vollton-Fills, 512x512, kein Outline, keine Texte, keine
externen Referenzen, keine Skripte/Handler — genau wie salami.svg und die
Staging-Regeln (CHECKLIST.md). Palette ist Set-weit einheitlich, damit die
neuen Icons neben den Flaticon-Dateien wirken.

Die Karten-Kachel skaliert jedes Icon per preserveAspectRatio auf die
Kachel; fuellt die Zeichnung den 512er-Canvas nicht, erscheint sie kleiner
als die (canvas-fuellenden) Flaticon-Dateien. Deshalb misst main() pro
Datei die Content-BBox via Chromium (Playwright) und skaliert den Inhalt
so, dass er ~94 % des Canvas fuellt (FILL). Ohne Playwright bleibt der
Frueher-Stand (volles Canvas-Attribut, Inhalt ggf. kleiner).

Aufruf:  python3 tools/generate_icons.py          # schreibt icons-staging/items/
"""
from __future__ import annotations
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "icons-staging", "items")

# ------------------------------------------------------------- Palette
CREAM   = "#F6DCC6"; CREAM2  = "#EAC9A4"
GREEN   = "#77B255"; GREEN_D = "#2B572A"; GREEN_L = "#A8D08D"
DGREEN  = "#3D6B35"
RED     = "#DE5C50"; RED_D   = "#C0392B"; BERRY   = "#C0392B"
ORANGE  = "#F5A24A"; ORANGE_D= "#D97C1B"
YELL    = "#F6D55C"; YELL_D  = "#E8A917"
BROWN   = "#A9713C"; BROWN_D = "#7C4A1E"; TAN = "#C9995C"
PURPLE  = "#9B59B6"; PURPLE_D= "#7B3E93"
BLUE    = "#4FA3E3"; BLUE_D  = "#2E6DA4"
GRAY    = "#AEB6BD"; GRAY_D  = "#82898F"
MET     = "#C9D1D6"; MET_D   = "#9AA5AC"
PINK    = "#F2A6C6"; PINK_D  = "#D96A9C"
WHITE   = "#FBF3E6"; BLACK   = "#3E3A39"

def C(cx, cy, r, f, op=None):
    return '<circle cx="%d" cy="%d" r="%d" fill="%s"%s/>' % (cx, cy, r, f, op and ' opacity="%s"' % op or "")

def E(cx, cy, rx, ry, f, rot=0, op=None):
    t = ' transform="rotate(%d %d %d)"' % (rot, cx, cy) if rot else ""
    return '<ellipse cx="%d" cy="%d" rx="%d" ry="%d" fill="%s"%s%s/>' % (cx, cy, rx, ry, f, t, op and ' opacity="%s"' % op or "")

def RR(x, y, w, h, rx, ry, f, rot=None, op=None):
    t = ' transform="rotate(%s %s %s)"' % (rot[0], x + w // 2, y + h // 2) if rot else ""
    return '<rect x="%d" y="%d" width="%d" height="%d" rx="%d" ry="%d" fill="%s"%s%s/>' % (x, y, w, h, rx, ry, f, t, op and ' opacity="%s"' % op or "")

def PT(d, f, op=None):
    return '<path d="%s" fill="%s"%s/>' % (d, f, op and ' opacity="%s"' % op or "")

def ST(d, c, w):
    return '<path d="%s" stroke="%s" stroke-width="%d" fill="none" stroke-linecap="round"/>' % (d, c, w)

def HIL(cx, cy, rx, ry, rot=0):
    return E(cx, cy, rx, ry, CREAM, rot=rot, op="0.45")

def svg(inner, scale=None):
    """Wrapt den Inhalt optional in eine zentrierte Scale-Transform.

    Die Karte rendert jedes Item-Icon inline und skaliert es mit
    preserveAspectRatio="xMidYMid meet" auf die Kachel. Fuellt die
    Zeichnung den 512er-Canvas nicht annaehernd (Flaticon-Dateien tun
    das), erscheint das Icon in der Kachel kleiner als die alten.
    Deshalb: Content-BBox per Chromium messen und die Zeichnung so
    skalieren, dass sie ~94 % des Canvas ausfuellt. Skaliert wird um
    (256,256), damit Zentrierung und Strichbreiten proportional bleiben.
    """
    if scale is not None and abs(scale - 1.0) > 0.005:
        inner = '<g transform="translate(256 256) scale(%g) translate(-256 -256)">%s</g>' % (scale, inner)
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" '
            'height="512">' + inner + "</svg>")

# Ziel-Fuellgrad des Canvas nach BBox-Skalierung (Kachel-Render)
FILL = 0.94

def measure_scales(icons):
    """Content-BBox je Icon via Chromium; liefert Scale-Faktoren.

    Ohne Playwright/Chromium: leeres Dict -> Dateien bleiben unskaliert
    (weiterhin gueltig, nur in der Kachel kleiner).
    """
    try:
        from playwright.sync_api import sync_playwright
        import glob as _glob
        hits = sorted(_glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome")))
        if not hits:
            return {}
        out = {}
        with sync_playwright() as pw:
            b = pw.chromium.launch(headless=True, executable_path=hits[-1],
                                   args=["--no-sandbox", "--disable-dev-shm-usage"])
            pg = b.new_page()
            for fn, inner in icons.items():
                pg.set_content('<body style="margin:0">' + svg(inner) + "</body>")
                out[fn] = pg.evaluate(
                    "() => { const s = document.querySelector('svg');"
                    " const b = s.getBBox(); return [b.width, b.height]; }")
            b.close()
        scales = {}
        for fn, (w, h) in out.items():
            m = max(w or 0, h or 0)
            if m <= 0:
                continue
            s = 512.0 * FILL / m
            scales[fn] = max(0.5, min(3.0, s))
        return scales
    except Exception as e:
        print("BBox-Skalierung uebersprungen (Playwright/Chromium fehlt: %s)" % e)
        return {}

def leaf(cx, cy, ln, c=GREEN, rot=0, wd=None):
    wd = (wd or int(ln * 0.42))
    d = "M%d %d Q%d %d %d %d Q%d %d %d %d Z" % (cx, cy, cx + wd, cy - ln // 2, cx, cy - ln,
                                                cx - wd, cy - ln // 2, cx, cy)
    return '<path d="%s" fill="%s" transform="rotate(%d %d %d)"/>' % (d, c, rot, cx, cy)

def bottle(body_c, cap_c, label_c, label_h=60):
    """Standflasche: Flasche + Henkelloses Label."""
    return (RR(196, 128, 120, 40, 8, 8, cap_c) + RR(206, 150, 100, 44, 8, 8, MET_D)
            + PT("M196 194 h120 q26 22 26 60 v118 a30 30 0 0 1 -30 30 h-112 a30 30 0 0 1 -30 -30 v-118 q0 -38 26 -60 Z", body_c)
            + RR(196, 330, 120, label_h, 10, 10, label_c))

def jar(lid_c, body_c, content_c=None):
    return (PT("M166 120 h180 v52 h-180 Z", MET_D)
            + RR(154, 150, 204, 34, 10, 10, MET)
            + PT("M166 184 h180 q14 200 -20 242 q-70 22 -140 0 q-34 -42 -20 -242 Z", body_c))
def drop(cx, cy, s, f, rot=0):
    d = ("M%d %d C%d %d %d %d %d %d C%d %d %d %d %d %d C%d %d %d %d %d %d Z" % (
        cx, cy - 2.6 * s,
        cx - 1.8 * s, cy - 1.4 * s, cx - 2.2 * s, cy + 0.2 * s, cx - 1.6 * s, cy + 1.2 * s,
        cx - 0.8 * s, cy + 2.4 * s, cx + 0.8 * s, cy + 2.4 * s, cx + 1.6 * s, cy + 1.2 * s,
        cx + 2.2 * s, cy + 0.2 * s, cx + 1.8 * s, cy - 1.4 * s, cx, cy - 2.6 * s))
    return '<path d="%s" fill="%s" transform="rotate(%d %d %d)"/>' % (d, f, rot, cx, cy)

def steam(cx, cy, c=CREAM):
    return (ST("M%d %d q22 -28 0 -56 t22 -56" % (cx - 26, cy), c, 16)
            + ST("M%d %d q22 -28 0 -56" % (cx + 30, cy - 10), c, 16))

def bowl(c, rim_c):
    return (PT("M106 286 h300 q0 96 -82 120 q-68 16 -136 0 q-82 -24 -82 -120 Z", c)
            + E(256, 286, 150, 40, rim_c))

def pot(c, lid_c):
    return (RR(146, 236, 220, 140, 26, 26, c)
            + E(256, 236, 110, 34, lid_c)
            + RR(206, 214, 100, 26, 10, 10, lid_c)
            + PT("M128 268 q-26 14 0 34", "none"))

def tin(c, lid_c, hole_c):
    return (E(256, 220, 130, 62, c) + E(256, 220, 130, 20, MET_D)
            + E(256, 214, 96, 40, hole_c))

def cube_iso(x, y, size, top_c, left_c, right_c):
    s = size
    top = "M%d %d L%d %d L%d %d L%d %d Z" % (x, y, x + s, y, x + s + s * 0.45, y - s * 0.5, x + s * 0.45, y - s * 0.5)
    left = "M%d %d L%d %d L%d %d L%d %d Z" % (x, y, x + s, y, x + s, y + s, x, y + s)
    right = "M%d %d L%d %d L%d %d L%d %d Z" % (x + s, y, x + s, y + s, x + s + s * 0.45, y + s - s * 0.5, x + s * 0.45 + s, y - s * 0.5)
    return PT(left, left_c) + PT(right, right_c) + PT(top, top_c)

def pack(c, label_c, motif=None):
    return (RR(148, 148, 216, 216, 18, 18, c) + RR(168, 200, 176, 112, 12, 12, label_c) + (motif or ""))

def tube(c, cap_c, label_c):
    return (RR(196, 128, 120, 46, 12, 12, cap_c)
            + PT("M196 174 h120 l16 210 q-76 28 -152 0 Z", c)
            + RR(206, 300, 100, 56, 10, 10, label_c))

def tube_stand(c, cap_c, label_c):
    return (RR(212, 110, 88, 44, 10, 10, cap_c)
            + PT("M212 154 h88 l10 224 q-54 26 -108 0 Z", c)
            + RR(216, 300, 80, 50, 10, 10, label_c))

# ------------------------------------------------------------- Icons
I = {}

# ---- Obst & Gemuese -------------------------------------------------
I["ingwer.svg"] = (PT("M150 262 q-20 -66 46 -96 q56 -24 116 8 q66 32 84 106 q14 62 -38 96 q-74 42 -148 -10 q-58 -42 -60 -104 Z", TAN)
    + PT("M198 236 q-8 -40 40 -54 q44 -12 74 22 q26 30 -6 62 q-44 40 -88 12 q-30 -20 -20 -42 Z", BROWN, op="0.35")
    + E(356, 340, 62, 46, CREAM) + E(356, 340, 44, 30, TAN) + C(356, 340, 12, CREAM2))
I["rhabarber.svg"] = (ST("M172 400 L196 170", PINK, 34) + ST("M260 402 L256 168", RED, 34)
    + ST("M336 398 L314 172", PINK, 34)
    + leaf(196, 150, 96, GREEN, rot=-30) + leaf(256, 148, 110, GREEN_D) + leaf(316, 152, 96, GREEN, rot=30))
I["spitzkohl.svg"] = (PT("M256 96 q96 110 62 216 q-62 42 -124 0 q-34 -106 62 -216 Z", GREEN_L)
    + PT("M256 128 q66 96 42 190 q-42 30 -84 0 q-24 -94 42 -190 Z", GREEN)
    + PT("M256 168 q40 76 22 152 q-22 18 -44 0 q-18 -76 22 -152 Z", DGREEN))
I["heidelbeeren.svg"] = (leaf(360, 150, 80, GREEN, rot=40) + HIL(200, 208, 60, 40, -20)
    + C(196, 258, 62, BLUE) + C(290, 224, 54, BLUE_D) + C(352, 296, 58, BLUE)
    + C(236, 340, 60, BLUE_D) + C(322, 384, 50, BLUE) + C(152, 352, 48, BLUE)
    + C(196, 258, 14, PURPLE_D) + C(290, 224, 12, PURPLE) + C(352, 296, 13, PURPLE_D)
    + C(236, 340, 13, PURPLE) )
I["feige.svg"] = (PT("M256 108 q36 28 88 34 q58 8 52 78 q-6 128 -118 186 q-112 -58 -118 -186 q-6 -70 52 -78 q52 -6 44 -34 Z", PURPLE)
    + PT("M256 158 q54 22 62 92 q6 78 -62 128 q-68 -50 -62 -128 q8 -70 62 -92 Z", CREAM)
    + C(236, 250, 7, RED_D) + C(276, 250, 7, RED_D) + C(256, 290, 7, RED_D)
    + C(256, 212, 7, RED_D) + C(236, 320, 7, RED_D) + C(276, 320, 7, RED_D))
I["dill.svg"] = (ST("M256 400 V210", GREEN_D, 12) + ST("M196 392 L226 224", GREEN, 10)
    + ST("M320 392 L288 226", GREEN, 10)
    + ST("M256 210 q-60 -60 -96 -60", GREEN_D, 10) + ST("M256 210 q60 -60 96 -60", GREEN_D, 10)
    + ST("M256 160 V96", GREEN_D, 10)
    + ST("M160 150 l-34 18 M160 150 l24 -34 M160 150 l30 8", GREEN, 8)
    + ST("M352 150 l34 18 M352 150 l-24 -34 M352 150 l-30 8", GREEN, 8)
    + ST("M256 96 l-36 22 M256 96 l36 22 M256 96 l0 -40 M256 130 l-22 24 M256 130 l22 24", GREEN, 8)
    + ST("M226 316 l44 -20 M236 342 l58 -24 M246 366 l68 -28", GREEN, 9)
    + E(256, 400, 40, 10, CREAM))
I["petersilie.svg"] = (ST("M256 400 L244 260", GREEN_D, 14)
    + leaf(200, 190, 96, GREEN, rot=-48) + leaf(230, 160, 110, GREEN_D, rot=-14)
    + leaf(292, 156, 110, GREEN, rot=18) + leaf(320, 196, 92, DGREEN, rot=52)
    + E(256, 400, 40, 10, CREAM2))

# ---- Brot & Backwaren ----------------------------------------------
I["brezeln.svg"] = (ST("M158 334 q-40 -92 30 -168 q70 -76 168 -40", BROWN, 54)
    + ST("M158 334 q96 40 176 -6 q86 -50 74 -154", BROWN_D, 54)
    + ST("M226 118 q-6 120 84 156", BROWN, 54)
    + C(160, 132, 9, CREAM) + C(196, 108, 9, CREAM) + C(330, 140, 9, CREAM)
    + C(386, 196, 9, CREAM) + C(352, 330, 9, CREAM) + C(236, 300, 9, CREAM))
I["milchreis.svg"] = (PT("M118 300 h276 q-4 84 -76 106 q-66 16 -124 0 q-72 -22 -76 -106 Z", WHITE)
    + E(256, 300, 138, 44, CREAM2)
    + PT("M170 296 q40 -50 86 -44 q52 -8 88 44 Z", WHITE)
    + C(206, 262, 9, CREAM2) + C(256, 250, 9, CREAM2) + C(300, 264, 9, CREAM2)
    + ST("M186 356 q70 34 140 0", BLUE, 14))
I["pudding.svg"] = (RR(146, 296, 220, 30, 14, 14, YELL_D) + PT("M176 296 h160 v-24 q-8 -30 -40 -34 q8 -20 -16 -32 q-44 -18 -74 6 q-22 -4 -30 26 Z", CREAM2)
    + E(256, 244, 74, 26, YELL) + C(256, 214, 18, RED_D))
I["zwieback.svg"] = (E(256, 262, 150, 96, BROWN, rot=-8) + E(256, 254, 128, 76, TAN, rot=-8)
    + C(206, 240, 16, BROWN, op="0.35") + C(300, 232, 16, BROWN, op="0.35")
    + C(256, 276, 16, BROWN, op="0.35") + C(214, 288, 16, BROWN, op="0.35")
    + C(300, 276, 16, BROWN, op="0.35"))
I["bruehwuerfel.svg"] = (cube_iso(170, 240, 108, YELL, ORANGE_D, BROWN)
    + C(200, 300, 8, CREAM) + C(236, 300, 8, CREAM) + C(200, 336, 8, CREAM)
    + ST("M256 120 q30 -22 8 -46", GRAY, 12))
I["milchreis.svg"] = (PT("M118 300 h276 q-4 84 -76 106 q-66 16 -124 0 q-72 -22 -76 -106 Z", WHITE)
    + E(256, 300, 138, 44, CREAM2)
    + PT("M170 296 q40 -48 86 -44 q50 -6 86 44 Z", WHITE)
    + C(206, 262, 9, CREAM2) + C(256, 250, 9, CREAM2) + C(300, 264, 9, CREAM2)
    + ST("M186 356 q70 34 140 0", BLUE, 14))
I["muesli.svg"] = (bowl(BLUE_D, CREAM)
    + C(200, 276, 16, BROWN) + C(246, 264, 14, TAN) + C(296, 272, 16, BROWN_D)
    + C(226, 296, 13, CREAM2) + C(276, 296, 13, GREEN_L) + C(180, 306, 11, CREAM2)
    + C(322, 298, 12, BROWN) + PT("M256 148 q10 -40 -14 -54", "none"))
I["muesliriegel.svg"] = (PT("M128 220 h256 q20 0 20 20 v44 q0 20 -20 20 H128 q-20 0 -20 -20 v-44 q0 -20 20 -20 Z", TAN)
    + RR(118, 210, 276, 20, 10, 10, MET)
    + C(180, 260, 10, BROWN) + C(222, 260, 10, BROWN_D) + C(268, 260, 10, CREAM)
    + C(310, 260, 10, BROWN) + RR(148, 238, 216, 14, 7, 7, CREAM, op="1"))
I["cornflakes.svg"] = (pack(YELL, WHITE, "") + RR(168, 200, 176, 46, 8, 8, RED_D)
    + RR(168, 262, 176, 34, 8, 8, CREAMEX if False else CREAM2)
    + PT("M200 336 h-8 q-16 -18 12 -30 q8 -18 30 -10 q26 -14 36 10 q22 4 12 30 Z", BROWN))
I["griess.svg"] = (bowl(RED_D, CREAM) + E(256, 296, 118, 40, CREAM)
    + C(212, 290, 7, CREAM2) + C(254, 282, 7, CREAM2) + C(296, 288, 7, CREAM2)
    + C(232, 306, 7, CREAM2) + C(278, 306, 7, CREAM2))
I["bruehe.svg"] = (pot(MET_D, MET) + steam(256, 180, GRAY)
    + E(256, 268, 82, 24, ORANGE) + ST("M196 340 q30 18 60 6", MET, 14))

# ---- Fleisch & Fisch -----------------------------------------------
I["salami.svg"] = ('<g transform="rotate(-30 256 256)">'
    '<rect x="106" y="206" width="300" height="100" rx="50" fill="#C0392B"/>'
    '<rect x="126" y="218" width="256" height="34" rx="17" fill="#D9544A"/>'
    '<circle cx="160" cy="268" r="11" fill="#F6DCC6"/><circle cx="210" cy="260" r="8" fill="#F6DCC6"/>'
    '<circle cx="258" cy="274" r="12" fill="#F6DCC6"/><circle cx="306" cy="262" r="8" fill="#F6DCC6"/>'
    '<circle cx="350" cy="270" r="9" fill="#F6DCC6"/></g>'
    '<circle cx="350" cy="312" r="82" fill="#8E2A20"/><circle cx="350" cy="312" r="64" fill="#E2685C"/>'
    '<circle cx="328" cy="292" r="13" fill="#F6DCC6"/><circle cx="372" cy="320" r="10" fill="#F6DCC6"/>'
    '<circle cx="340" cy="336" r="8" fill="#F6DCC6"/><circle cx="368" cy="288" r="7" fill="#F6DCC6"/>')
# (ursprünglich handgebaut 2027-01-01, in den Generator ueberfuehrt)
I["calamari.svg"] = (PT("M256 84 q74 0 74 92 v76 h-148 v-76 q0 -92 74 -92 Z", CREAM)
    + ST("M196 254 q-8 54 -40 62", PINK, 20) + ST("M232 254 q-4 62 -28 78", PINK, 20)
    + ST("M280 254 q4 62 28 78", PINK, 20) + ST("M316 254 q8 54 40 62", PINK, 20)
    + E(238, 140, 8, 12, BLACK) + E(274, 140, 8, 12, BLACK))
I["mortadella.svg"] = (RR(96, 218, 320, 108, 54, 54, PINK, rot=(-8,))
    + E(150, 258, 12, 12, CREAM, rot=-8) + E(214, 240, 10, 10, CREAM, rot=-8)
    + E(284, 262, 13, 13, CREAM, rot=-8) + E(348, 244, 10, 10, CREAM, rot=-8)
    + E(246, 300, 11, 11, CREAM, rot=-8) + E(318, 298, 9, 9, CREAM, rot=-8))
I["bregenwurst.svg"] = (PT("M118 246 q-14 -62 52 -74 q78 -14 180 6 q96 18 116 62 q12 44 -70 56 q-120 18 -212 6 q-54 -8 -66 -56 Z", BROWN_D)
    + ST("M118 246 q-24 -36 -52 -26", TAN, 16) + ST("M466 244 q26 -22 40 -8", TAN, 16)
    + HIL(200, 220, 44, 20, -12) + C(210, 214, 10, CREAM, op="0.6"))
I["kaviar.svg"] = (tin(MET, MET_D, BLACK)
    + C(214, 214, 10, PURPLE) + C(256, 206, 10, PURPLE_D) + C(298, 214, 10, PURPLE)
    + C(236, 190, 9, PURPLE_D) + C(276, 188, 9, PURPLE)
    + RR(166, 322, 180, 26, 12, 12, MET))

# ---- Trockenwaren --------------------------------------------------
I["kapern.svg"] = (bowl(GREEN_D, CREAM)
    + C(198, 268, 22, GREEN_L) + C(254, 254, 23, GREEN) + C(308, 266, 20, GREEN_L)
    + C(230, 296, 19, GREEN) + C(282, 296, 18, GREEN_D) + C(256, 314, 16, GREEN_L))
I["gewuerze.svg"] = (RR(122, 218, 84, 160, 12, 12, WHITE) + RR(132, 190, 64, 30, 8, 8, RED_D)
    + R(142, 258, 44, 92, 0, 0, RED) if False else "")
I["gewuerze.svg"] = (RR(122, 218, 84, 160, 12, 12, WHITE) + RR(132, 190, 64, 30, 8, 8, RED_D)
    + RR(140, 262, 48, 96, 6, 6, RED)
    + RR(214, 218, 84, 160, 12, 12, WHITE) + RR(224, 190, 64, 30, 8, 8, GREEN_D)
    + RR(232, 262, 48, 96, 6, 6, GREEN)
    + RR(306, 218, 84, 160, 12, 12, WHITE) + RR(316, 190, 64, 30, 8, 8, ORANGE_D)
    + RR(324, 262, 48, 96, 6, 6, ORANGE))
I["cornflakes.svg"] = (pack(YELL, WHITE, "")
    + RR(168, 196, 176, 48, 8, 8, RED_D)
    + RR(168, 258, 176, 34, 8, 8, CREAM2)
    + PT("M196 352 h-10 q-14 -18 10 -30 q6 -16 26 -10 q24 -14 34 8 q20 4 12 32 Z", BROWN)
    + PT("M262 352 h-8 q-12 -16 8 -26 q6 -14 24 -8 q20 -12 28 6 q18 4 10 28 Z", BROWN, op="0.8"))
I["muesliriegel.svg"] = (RR(116, 228, 164, 100, 14, 14, MET)
    + RR(236, 228, 180, 100, 14, 14, TAN)
    + C(284, 274, 14, BROWN) + C(330, 270, 14, BROWN_D) + C(372, 278, 12, CREAM)
    + ST("M148 228 v100 M196 228 v100", MET_D, 8) + ST("M236 260 l56 34", CREAM, 10))
I["essiggurken.svg"] = (jar(GREEN_D, MET) + RR(206, 244, 100, 32, 12, 12, GREEN_L)
    + E(238, 320, 24, 78, GREEN, rot=8) + E(286, 320, 24, 72, GREEN_D, rot=-10)
    + E(262, 386, 24, 46, GREEN_L, rot=4) + E(256, 250, 74, 18, CREAM2, op="0.5"))
I["oliven.svg"] = (ST("M256 396 q-8 -110 34 -176", BROWN_D, 14)
    + leaf(300, 208, 70, GREEN_D, rot=38) + leaf(280, 216, 66, GREEN, rot=-18)
    + C(232, 262, 34, GREEN) + C(286, 298, 30, GREEN_D) + C(238, 330, 30, GREEN)
    + C(232, 262, 10, RED_D) + C(286, 298, 9, RED_D))
I["sauerkraut.svg"] = (bowl(BLUE, CREAM)
    + PT("M150 282 q20 -70 106 -74 q86 4 106 74 Z", CREAM2)
    + ST("M180 260 q30 -22 74 -24", YELL_D, 10) + ST("M250 236 q36 -2 62 22", YELL, 10)
    + ST("M206 278 q44 -16 96 -4", YELL, 10))
I["tkbeeren.svg"] = (PT("M156 128 q0 -30 34 -28 h132 q34 -2 34 28 v210 q-100 62 -200 0 Z", BLUE)
    + RR(196, 92, 120, 26, 12, 12, WHITE, op="1")
    + ST("M256 220 l0 72 M256 220 l-26 20 M256 220 l26 20 M232 256 l-30 6 M280 256 l30 6",
         WHITE, 14) + C(214, 250, 12, PURPLE) + C(296, 250, 12, PURPLE)
    + ST("M256 292 l-24 18 M256 292 l24 18", WHITE, 14))
I["gemuesepfanne.svg"] = (PT("M120 260 h272 q-6 90 -86 112 q-56 14 -100 0 q-80 -22 -86 -112 Z", BLACK)
    + E(256, 260, 136, 40, MET)
    + RR(210, 258, 50, 22, 10, 10, GREEN) + E(282, 262, 16, 16, RED)
    + E(236, 270, 14, 14, ORANGE) + RR(286, 250, 44, 16, 8, 8, YELL, rot=(-6,))
    + PT("M392 250 q66 -12 58 66", "none"))
I["sekt.svg"] = (PT("M226 116 h60 v86 q0 30 22 48 q26 22 26 64 q0 66 -78 66 q-78 0 -78 -66 q0 -42 26 -64 q22 -18 22 -48 Z", DGREEN)
    + PT("M240 96 h32 v34 h-32 Z", YELL_D) + RR(234, 88, 44, 22, 8, 8, YELL_D)
    + C(256, 320, 6, CREAM, op=".8") + C(232, 352, 5, CREAM, op=".6") + C(282, 348, 5, CREAM, op=".6"))
I["ayran.svg"] = (PT("M190 140 h132 l-14 256 q-52 20 -104 0 Z", WHITE)
    + PT("M204 240 h104 l-8 148 q-44 16 -88 0 Z", CREAM)
    + RR(196, 296, 120, 48, 8, 8, BLUE))
I["trockenobst.svg"] = (E(196, 250, 62, 46, ORANGE, rot=-14) + E(300, 236, 60, 44, YELL, rot=8)
    + E(254, 336, 66, 46, BROWN, rot=4) + E(346, 316, 48, 36, ORANGE_D, rot=-10)
    + E(256, 236, 40, 12, CREAM2, rot=-14))
I["lakritz.svg"] = (ST("M162 388 L248 152", BLACK, 30) + ST("M258 396 L292 156", BLACK, 30)
    + ST("M370 384 L334 150", BLACK, 30)
    + ST("M248 152 q10 -24 -6 -34", GRAY_D, 16) + ST("M292 156 q8 -22 -6 -30", GRAY_D, 14)
    + ST("M334 150 q10 -22 -4 -30", GRAY_D, 14))
I["lutscher.svg"] = (ST("M256 300 V400", BROWN_D, 20)
    + C(256, 226, 88, PINK) + C(232, 202, 22, PINK_D) + C(284, 246, 16, PINK_D)
    + PT("M256 226 a88 88 0 0 0 -88 88", CREAM))
I["kaviar.svg"] = (tin(MET, MET_D, BLACK)
    + C(214, 212, 11, PURPLE) + C(256, 204, 11, PURPLE_D) + C(298, 212, 11, PURPLE)
    + C(236, 188, 9, PURPLE_D) + C(278, 186, 9, PURPLE)
    + RR(166, 320, 180, 26, 12, 12, MET))

# ---- Tiefkuehlprodukte ---------------------------------------------
I["tkbeeren.svg"] = (PT("M156 128 q0 -30 34 -28 h132 q34 -2 34 28 v210 q-100 62 -200 0 Z", BLUE)
    + RR(196, 90, 120, 26, 12, 12, WHITE)
    + ST("M256 210 v66 M256 210 l-28 20 M256 210 l28 20M230 250 l-32 6 M282 250 l32 6",
         WHITE, 13)
    + C(214, 244, 12, PURPLE) + C(298, 244, 12, PURPLE)
    + ST("M256 288 l-26 20 M256 288 l26 20", WHITE, 13))

# ---- Haushalt & Hygiene --------------------------------------------
I["zahnbuerste.svg"] = (PT("M100 300 q0 -30 32 -30 h150 q54 0 54 34 q0 26 -30 22 h-174 q-32 0 -32 -26 Z", BLUE)
    + RR(336, 282, 96, 44, 20, 20, CREAM)
    + ST("M348 282 l8 -34 M362 282 l8 -34 M376 282 l8 -34 M390 282 l8 -34 M404 282 l8 -34", WHITE, 12)
    + C(150, 284, 10, WHITE, op=".7"))
I["biobeutel.svg"] = (PT("M156 152 h200 l16 240 q-116 34 -232 0 Z", TAN)
    + PT("M176 152 l40 -54 h80 l40 54 Z", CREAM2)
    + leaf(256, 300, 70, GREEN_D) + leaf(228, 320, 54, GREEN, rot=-42)
    + RR(196, 380, 120, 18, 8, 8, BROWN, op="0.5"))
I["geschirrtabs.svg"] = (PT("M148 158 q0 -26 30 -24 h156 q30 -2 30 24 v180 q-108 42 -216 0 Z", BLUE_D)
    + E(200, 330, 34, 26, WHITE) + E(266, 330, 34, 26, WHITE)
    + C(200, 316, 10, CREAM) + C(266, 316, 10, CREAM) + E(234, 250, 20, 14, WHITE, op=".6"))
I["spuelschwamm.svg"] = (PT("M118 226 q0 -30 34 -30 h208 q34 0 34 30 v94 q0 28 -34 28 H152 q-34 0 -34 -28 Z", YELL)
    + PT("M118 320 h276 v28 q0 26 -34 26 H152 q-34 0 -34 -26 Z", GREEN)
    + E(190, 262, 18, 12, YELL_D) + E(272, 286, 16, 11, YELL_D) + E(332, 254, 14, 10, YELL_D)
    + E(238, 334, 12, 8, GREEN_D) + E(300, 334, 12, 8, GREEN_D) + E(348, 334, 11, 8, GREEN_D))
I["batterien.svg"] = (RR(146, 190, 74, 220, 16, 16, BLUE) + RR(158, 172, 50, 20, 6, 6, MET)
    + RR(292, 190, 74, 220, 16, 16, RED_D) + RR(304, 172, 50, 20, 6, 6, MET)
    + ST("M183 236 v120", MET, 10) + ST("M329 236 v120", MET, 10)
    + PT("M158 336 h50 q10 -20 0 -36 h-50 q-6 20 0 36 Z", WHITE, op=".85")
    + RR(296, 330, 66, 26, 6, 6, WHITE, op=".85"))
I["zahnseide.svg"] = (RR(170, 170, 172, 180, 24, 24, CREAM2)
    + E(256, 170, 86, 24, MET)
    + C(256, 262, 42, WHITE) + ST("M256 220 V150", MET_D, 8)
    + ST("M148 352 q108 44 216 0", BLUE, 12))
I["wattestaebchen.svg"] = (ST("M172 400 L268 176", MET, 14) + ST("M340 400 L244 176", MET, 14)
    + ST("M258 396 L256 190", MET, 14)
    + C(268, 164, 34, WHITE) + C(244, 164, 34, WHITE) + C(256, 182, 30, WHITE))
I["sonnencreme.svg"] = (tube_stand(ORANGE, ORANGE_D, WHITE)
    + C(256, 268, 40, YELL) + ST("M256 216 v18 M256 324 v-18 M206 268 h18 M288 268 h18 "
                                 "M220 232 l14 14 M292 232 l-14 14 M220 304 l14 -14 M292 304 l-14 -14", YELL_D, 11))
I["haarspuelung.svg"] = (bottle(PURPLE, PURPLE_D, WHITE)
    + drop(256, 300, 40, PURPLE, rot=12))
I["haargel.svg"] = (RR(172, 190, 168, 40, 10, 10, GREEN_D)
    + PT("M172 230 h168 q6 120 -22 146 q-62 22 -124 0 q-28 -26 -22 -146 Z", MET)
    + PT("M196 302 q60 -70 120 -2 q10 34 -34 44 q-58 14 -86 -14 q-16 -16 0 -28 Z", GREEN_L))
I["rasierschaum.svg"] = (RR(206, 180, 100, 34, 10, 10, MET_D)
    + PT("M196 214 h120 q16 150 -8 180 q-52 20 -104 0 q-24 -30 -8 -180 Z", RED_D)
    + C(202, 158, 36, WHITE) + C(258, 146, 42, WHITE) + C(310, 156, 34, WHITE)
    + C(232, 122, 28, WHITE) + C(296, 128, 26, WHITE))
I["vitamine.svg"] = (RR(178, 178, 156, 34, 10, 10, ORANGE_D)
    + PT("M178 212 h156 q8 130 -16 156 q-62 20 -124 0 q-24 -26 -16 -156 Z", WHITE)
    + RR(196, 268, 46, 24, 12, 12, ORANGE, rot=(-18,)) + RR(262, 268, 46, 24, 12, 12, RED, rot=(12,))
    + C(256, 340, 20, CREAM2) + RR(230, 312, 52, 18, 9, 9, YELL))
I["backpapier.svg"] = (PT("M300 96 l96 320 q-88 30 -148 6 Q168 96 300 96 Z", TAN, op="0.9"))
I["backpapier.svg"] = (C(188, 262, 76, WHITE) + C(188, 262, 32, CREAM2)
    + PT("M188 186 q150 14 158 118 q6 98 -64 106 q-48 4 -54 -42 q-4 -32 28 -42 q-96 -24 -68 -140 Z", WHITE)
    + ST("M232 300 q50 8 68 -24", CREAM2, 12))
I["gluehbirne.svg"] = (C(256, 210, 108, YELL)
    + PT("M256 102 q108 4 108 110 q0 74 -56 108 v30 h-104 v-30 q-56 -34 -56 -108 Q148 106 256 102 Z", YELL_D, op="0.35")
    + C(256, 210, 108, YELL) + RR(226, 330, 60, 26, 8, 8, MET_D)
    + RR(232, 356, 48, 26, 6, 6, MET) + ST("M256 250 q-30 -10 -18 -44 q14 -36 18 -44", MET_D, 12)
    + ST("M256 250 q30 -10 18 -44", MET_D, 12))
I["kerze.svg"] = (RR(212, 218, 88, 190, 14, 14, CREAM) + ST("M256 218 V180", BLACK, 8)
    + PT("M256 92 q34 44 0 76 q-34 -32 0 -76 Z", YELL_D) + PT("M256 124 a22 26 0 0 0 0 44", ORANGE_D)
    + ST("M212 300 h88", CREAM2, 8) + ST("M212 340 h88", CREAM2, 8))
I["handschuhe.svg"] = (PT("M150 168 q0 -40 42 -40 q42 0 42 40 v210 q0 24 -42 24 q-42 0 -42 -24 Z", BLUE)
    + E(142, 268, 48, 34, BLUE, rot=-35)
    + RR(142, 380, 100, 44, 10, 10, BLUE_D)
    + PT("M370 168 q0 -40 -42 -40 q-42 0 -42 40 v210 q0 24 42 24 q42 0 42 -24 Z", RED)
    + E(378, 268, 48, 34, RED, rot=35)
    + RR(278, 380, 100, 44, 10, 10, RED_D))
I["deo.svg"] = (RR(216, 96, 80, 40, 12, 12, PINK_D)
    + RR(200, 136, 112, 54, 10, 10, MET)
    + PT("M200 190 h112 l10 224 q-66 26 -132 0 Z", PINK)
    + RR(212, 320, 88, 46, 10, 10, WHITE))
I["rasierklingen.svg"] = (RR(140, 196, 232, 52, 8, 8, MET)
    + ST("M196 200 v44 M256 200 v44 M316 200 v44", GRAY_D, 12)
    + RR(148, 258, 216, 44, 8, 8, MET)
    + ST("M200 262 v34 M260 262 v34 M316 262 v34", GRAY_D, 10)
    + RR(156, 312, 200, 38, 8, 8, WHITE)
    + ST("M210 316 v24 M256 316 v24 M306 316 v24", GRAY_D, 10))
I["medikamente.svg"] = (PT("M148 168 q0 -28 32 -26 h152 q32 -2 32 26 v176 q-108 40 -216 0 Z", WHITE)
    + E(256, 168, 108, 22, MET)
    + RR(172, 262, 54, 26, 13, 13, RED_D) + RR(228, 262, 54, 26, 13, 13, RED)
    + RR(196, 306, 46, 22, 11, 11, YELL) + RR(254, 306, 46, 22, 11, 11, YELL_D))
I["makeup.svg"] = (PT("M318 128 l24 22 -120 158 -34 -30 Z", MET)
    + PT("M188 278 l26 24 -20 22 Q156 316 168 276 Z", PINK_D)
    + E(222, 366, 84, 62, CREAM) + E(222, 360, 66, 44, PINK_D))
I["hustensaft.svg"] = (bottle(RED_D, WHITE, CREAM) + RR(206, 288, 100, 74, 10, 10, WHITE)
    + drop(256, 322, 22, RED_D) + RR(216, 128, 80, 26, 10, 10, PINK_D))
I["desinfektionsmittel.svg"] = (RR(210, 96, 92, 44, 10, 10, BLUE_D)
    + PT("M196 140 h120 q26 24 26 70 v120 q0 66 -86 66 q-86 0 -86 -66 v-120 q0 -46 26 -70 Z", BLUE)
    + PT("M242 240 h28 v34 h34 v28 h-34 v34 h-28 v-34 h-34 v-28 h34 Z", WHITE))
I["streichhoelzer.svg"] = (ST("M168 376 L222 208", TAN, 22) + ST("M256 380 L256 202", TAN, 22)
    + ST("M344 376 L290 208", TAN, 22)
    + PT("M214 214 q-8 -44 24 -56 q30 14 18 56 Z", RED_D) + C(256, 196, 26, RED_D)
    + PT("M288 214 q8 -44 -24 -56", RED_D, op="0"))
I["streichhoelzer.svg"] = (ST("M168 378 L224 210", TAN, 22) + ST("M256 382 L256 204", TAN, 22)
    + ST("M344 378 L288 210", TAN, 22)
    + C(224, 196, 24, RED_D) + C(256, 184, 26, RED) + C(288, 196, 24, RED_D))

def main():
    if not os.path.isdir(OUT): os.makedirs(OUT)
    scales = measure_scales(I)
    for fn, inner in sorted(I.items()):
        path = os.path.join(OUT, fn)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg(inner, scales.get(fn)))
    print("%d Dateien geschrieben nach %s (%d per BBox skaliert)" % (len(I), OUT, len(scales)))
    return 0

if __name__ == "__main__":
    sys.exit(main())
