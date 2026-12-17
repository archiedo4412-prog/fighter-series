"""Vector art for "YOU build this dragon": the dragon, its parts, the egg and the buddies.

Everything is drawn with Skia paths in dragon-local units: the feet stand on y = 0, the
dragon faces +x, an adult is about 650 units tall. draw_dragon() returns anchor points
(mouth, head, ...) in canvas coordinates for effects such as the breath attack.
"""
import math
import skia

def C(h, a=255):
    h = h.lstrip("#"); return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

OUT = "#1b0c2e"
EL = {  # base, light, dark, belly, accent, glow
    "fire":      dict(base="#ff6a3d", light="#ffb070", dark="#b8283a", belly="#ffe08a", accent="#ffd23f", glow="#ff8a2a", eye="#ffd23f"),
    "ice":       dict(base="#5cc4ff", light="#c8f1ff", dark="#2a64c8", belly="#eafcff", accent="#e9fbff", glow="#9fe8ff", eye="#1d4fa8"),
    "lightning": dict(base="#ffd23f", light="#fff3a6", dark="#d07a12", belly="#fffbe0", accent="#46e5ff", glow="#fff07a", eye="#1a8fd0"),
    "shadow":    dict(base="#7448e0", light="#a98cff", dark="#33187f", belly="#cdbcff", accent="#ff3fd8", glow="#c08cff", eye="#ff3fd8"),
    "egg":       dict(base="#efe6ff", light="#ffffff", dark="#a995d6", belly="#ffffff", accent="#ff3fd8", glow="#c08cff", eye="#2b1650"),
}
BONE = "#fff1d6"

# ------------------------------------------------------------------ geometry
def smooth(pts, closed=True):
    """Catmull-Rom spline through pts, as a Skia path."""
    p = skia.Path(); n = len(pts)
    p.moveTo(*pts[0])
    for i in range(n if closed else n - 1):
        p0 = pts[(i - 1) % n] if (closed or i > 0) else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (closed or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        p.cubicTo(*c1, *c2, *p2)
    if closed: p.close()
    return p

def poly(pts):
    p = skia.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); return p

def spline_pts(ctrl, n=40):
    """Sample a Catmull-Rom curve through the control points."""
    out = []; m = len(ctrl)
    for i in range(m - 1):
        p0 = ctrl[max(i - 1, 0)]; p1 = ctrl[i]; p2 = ctrl[i + 1]; p3 = ctrl[min(i + 2, m - 1)]
        for j in range(n // (m - 1)):
            t = j / (n // (m - 1)); t2, t3 = t * t, t * t * t
            out.append(tuple(.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1)))
    out.append(ctrl[-1]); return out

def tube(ctrl, w0, w1, n=40, cap=True):
    """A tapered tube (neck, tail, leg, horn) along a curve, with round caps."""
    pts = spline_pts(ctrl, n); m = len(pts); L, R = [], []
    for i, (x, y) in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, m - 1)]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d; w = (w0 + (w1 - w0) * i / (m - 1)) / 2
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    out = list(L)
    if cap:  # semicircle around the end
        (x, y), w = pts[-1], w1 / 2; a0 = math.atan2(L[-1][1] - y, L[-1][0] - x)
        out += [(x + w * math.cos(a0 - math.pi * k / 8), y + w * math.sin(a0 - math.pi * k / 8)) for k in range(1, 8)]
    out += R[::-1]
    if cap:
        (x, y), w = pts[0], w0 / 2; a0 = math.atan2(R[0][1] - y, R[0][0] - x)
        out += [(x + w * math.cos(a0 - math.pi * k / 8), y + w * math.sin(a0 - math.pi * k / 8)) for k in range(1, 8)]
    return poly(out), pts

def rot(pts, ang, cx=0, cy=0):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]

def paint(col, a=255):
    return skia.Paint(AntiAlias=True, Color=C(col, a) if isinstance(col, str) else col)

def stroke(col, w, a=255, cap=True):
    return skia.Paint(AntiAlias=True, Color=C(col, a), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeJoin=skia.Paint.kRound_Join, StrokeCap=skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap)

def glow(cv, path, col, sigma, a=200):
    p = skia.Paint(AntiAlias=True, Color=C(col, a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    cv.drawPath(path, p)

def ink(cv, path, base, light=None, dark=None, ow=8, shade=.12):
    """Fill with a cel-shaded look: base colour, a dark crescent bottom-right, a light one top-left, dark outline."""
    cv.drawPath(path, paint(base))
    if shade and (light or dark):
        b = path.getBounds(); s = max(4, min(b.width(), b.height()) * shade)
        if dark:
            q = skia.Path(path); q.offset(-s * .55, -s)
            cv.drawPath(skia.Op(path, q, skia.PathOp.kDifference_PathOp), paint(dark, 235))
        if light:
            q = skia.Path(path); q.offset(s * .35, s * .55)
            cv.drawPath(skia.Op(path, q, skia.PathOp.kDifference_PathOp), paint(light, 210))
    if ow: cv.drawPath(path, stroke(OUT, ow))

def tint(h, k):
    """Mix a colour toward the outline colour (k > 0) for far-side limbs."""
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(OUT[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(x + (y - x) * k) for x, y in zip(a, b))

# ------------------------------------------------------------------ parts
def foot(cv, x, y, pal, far=False):
    base = tint(pal["base"], .35) if far else pal["base"]
    for k in range(3):
        cx = x + 26 + k * 13
        cv.drawPath(poly([(cx - 9, y - 14), (cx + 14, y - 4), (cx - 4, y + 2)]), paint(BONE))
        cv.drawPath(poly([(cx - 9, y - 14), (cx + 14, y - 4), (cx - 4, y + 2)]), stroke(OUT, 4))
    p = skia.Path(); p.addOval(skia.Rect(x - 38, y - 40, x + 42, y + 2))
    ink(cv, p, base, None if far else pal["light"], tint(base, .3), ow=7)

def leg(cv, ctrl, w0, w1, pal, far=False):
    base = tint(pal["base"], .35) if far else pal["base"]
    p, pts = tube(ctrl, w0, w1)
    ink(cv, p, base, None if far else pal["light"], tint(base, .3), ow=7)
    foot(cv, pts[-1][0], pts[-1][1] + 2, pal, far)

WING_ARM = [(0, 0), (-105, -150), (-55, -320)]           # shoulder, elbow, wrist (the high point)
WING_TIPS = [(-215, -300), (-335, -235), (-395, -125), (-360, -15)]

def wing_edge(scallop=.22):
    wr = WING_ARM[2]; edge = [WING_ARM[0], WING_ARM[1], wr]; prev = wr
    for b in WING_TIPS:
        m = ((prev[0] + b[0]) / 2, (prev[1] + b[1]) / 2); m = (m[0] + (WING_ARM[1][0] - m[0]) * scallop, m[1] + (WING_ARM[1][1] - m[1]) * scallop)
        if prev is not wr: edge.append(m)
        edge.append(b); prev = b
    edge += [(-250, 30), (-120, 30)]
    return edge

def wing(cv, kind, pal, ang, far=False, t=0):
    """A wing whose shoulder is at (0, 0), drawn in its own rotated frame."""
    cv.save(); cv.rotate(math.degrees(ang))
    base = tint(pal["base"], .35) if far else pal["base"]; dk = tint(pal["dark"], .3 if far else 0)
    sh_, el, wr = WING_ARM
    if kind in ("bat", None):
        mem = poly(wing_edge())
        g = skia.GradientShader.MakeRadial(skia.Point(*wr), 420, [C(tint(base, .1)), C(dk), C(tint(dk, .35))])
        cv.drawPath(mem, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(mem, stroke(OUT, 7))
        for tp in WING_TIPS:
            b, _ = tube([wr, tp], 18, 7); cv.drawPath(b, paint(base)); cv.drawPath(b, stroke(OUT, 5))
    elif kind == "energy":
        mem = smooth(wing_edge(.3))
        glow(cv, mem, pal["glow"], 30, 220)
        g = skia.GradientShader.MakeRadial(skia.Point(*wr), 420, [C("#ffffff", 240), C(pal["light"], 230), C(pal["glow"], 150)])
        cv.drawPath(mem, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(mem, stroke("#ffffff", 6, 230))
        cv.save(); cv.clipPath(mem, doAntiAlias=True)
        for k in range(4):
            r = (t * 160 + k * 120) % 480
            cv.drawCircle(*wr, r, stroke("#ffffff", 7, int(170 * (1 - r / 480))))
        cv.restore()
    elif kind == "feather":
        c0, c1 = ("#ffffff", pal["light"]) if not far else (tint("#ffffff", .3), tint(pal["light"], .3))
        def along(u):  # point along the arm, u = 0 at the wrist, 1 at the shoulder
            if u < .5: a, b, k = wr, el, u / .5
            else: a, b, k = el, sh_, (u - .5) / .5
            return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        ends = [(-215, -300), (-300, -260), (-360, -190), (-395, -115), (-380, -40), (-330, 20), (-250, 45), (-160, 45)]
        for i, e in enumerate(ends):  # long flight feathers, back to front
            b0 = along(i / (len(ends) - 1) * .9)
            f, _ = tube([b0, ((b0[0] + e[0]) / 2, (b0[1] + e[1]) / 2 - 8), e], 40, 62)
            ink(cv, f, c0 if i % 2 == 0 else tint(c0, .07), None, tint(c1, .2), ow=5, shade=.12)
        for i in range(6):  # coverts
            b0 = along(.05 + i * .16); e = ends[min(i + 1, len(ends) - 1)]; e = (b0[0] + (e[0] - b0[0]) * .5, b0[1] + (e[1] - b0[1]) * .5)
            f, _ = tube([b0, e], 44, 54); ink(cv, f, c1, None, tint(c1, .25), ow=5, shade=.12)
    elif kind == "crystal":
        for i, tp in enumerate(WING_TIPS + [(-250, 40)]):
            bx, by = (wr[0] + el[0]) / 2 - i * 8, (wr[1] + el[1]) / 2 + i * 30; tx, ty = tp; w = 86 - i * 8
            dx, dy = tx - bx, ty - by; d = math.hypot(dx, dy); nx, ny = -dy / d * w / 2, dx / d * w / 2
            mx, my = bx + dx * .35, by + dy * .35
            shd = poly([(bx, by), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)])
            glow(cv, shd, pal["glow"], 14, 140)
            g = skia.GradientShader.MakeLinear([skia.Point(bx, by), skia.Point(tx, ty)], [C(pal["base"], 235), C(pal["light"], 235), C("#ffffff", 245)])
            cv.drawPath(shd, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(shd, stroke(OUT, 5))
            cv.drawPath(poly([(bx, by), (mx + nx * .25, my + ny * .25), (tx, ty)]), paint("#ffffff", 100))
    if kind != "energy":
        arm, _ = tube(WING_ARM, 36, 20); ink(cv, arm, base, None if far else pal["light"], tint(base, .3), ow=7)
        cv.drawCircle(*el, 13, paint(base)); cv.drawCircle(*el, 13, stroke(OUT, 5))
        cl = poly([(wr[0] - 8, wr[1] + 4), (wr[0] + 14, wr[1] - 30), (wr[0] + 12, wr[1] + 6)]); cv.drawPath(cl, paint(BONE)); cv.drawPath(cl, stroke(OUT, 4))
    cv.restore()

def tail(cv, pal, tip, sway, t):
    base_pts = [(-140, -175), (-250, -125), (-350, -85), (-430, -125), (-470, -205)]
    pts = [base_pts[0]] + [rot([p], sway * (i + 1) / 4, *base_pts[0])[0] for i, p in enumerate(base_pts[1:])]
    branches = [(pts, 1.0)]
    if tip == "double":
        p2 = [pts[2]] + rot([(x, y + 40) for x, y in pts[3:]], -.55, *pts[2])
        p2 = [pts[1], pts[2]] + [(x - 10, y + 70 + i * 25) for i, (x, y) in enumerate(pts[3:])]
        branches.insert(0, (p2, .9))
    for i, (bp, k) in enumerate(branches):
        p, sp = tube(bp, 84 * k if i == len(branches) - 1 else 46, 14)
        ink(cv, p, pal["base"] if i == len(branches) - 1 else tint(pal["base"], .25), pal["light"], pal["dark"], ow=8, shade=.1)
        # little spikes along the top of the tail
        for j in range(6, len(sp) - 4, 6):
            x, y = sp[j]; a = sp[j - 1]; b = sp[j + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
            nx, ny = dy / d, -dx / d; w = (84 - 70 * j / len(sp)) * .5 * k
            q = poly([(x - dx / d * 12 + nx * w * .8, y - dy / d * 12 + ny * w * .8), (x + nx * (w + 26), y + ny * (w + 26)), (x + dx / d * 12 + nx * w * .8, y + dy / d * 12 + ny * w * .8)])
            if ny < 0: cv.drawPath(q, paint(pal["accent"])); cv.drawPath(q, stroke(OUT, 5))
        end = sp[-1]; prev = sp[-4]; ang = math.atan2(end[1] - prev[1], end[0] - prev[0])
        tail_tip(cv, tip, end, ang, pal, t)

def tail_tip(cv, tip, end, ang, pal, t):
    x, y = end
    if tip == "club":
        for k in range(8):
            a = k * math.pi / 4 + ang
            s = poly([(x + 26 * math.cos(a - .35), y + 26 * math.sin(a - .35)), (x + 62 * math.cos(a), y + 62 * math.sin(a)), (x + 26 * math.cos(a + .35), y + 26 * math.sin(a + .35))])
            cv.drawPath(s, paint(BONE)); cv.drawPath(s, stroke(OUT, 5))
        p = skia.Path(); p.addCircle(x, y, 40); ink(cv, p, pal["dark"], pal["base"], tint(pal["dark"], .4), ow=7)
    elif tip == "blade":
        cv.save(); cv.translate(x, y); cv.rotate(math.degrees(ang))
        b = smooth([(-10, 0), (40, -70), (120, -40), (150, 0), (120, 40), (40, 70)])
        g = skia.GradientShader.MakeLinear([skia.Point(0, -70), skia.Point(0, 70)], [C("#ffffff"), C("#c7cde6"), C("#7d86ad")])
        cv.drawPath(b, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(b, stroke(OUT, 7))
        cv.drawPath(smooth([(20, -30), (110, -20), (140, 0)], closed=False), stroke("#ffffff", 5, 200))
        cv.restore()
    elif tip == "orb":
        pulse = 1 + .08 * math.sin(t * 6)
        p = skia.Path(); p.addCircle(x, y, 44 * pulse); glow(cv, p, pal["glow"], 30, 230)
        g = skia.GradientShader.MakeRadial(skia.Point(x - 10, y - 12), 46 * pulse, [C("#ffffff"), C(pal["light"]), C(pal["glow"])])
        p2 = skia.Path(); p2.addCircle(x, y, 34 * pulse); cv.drawPath(p2, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(p2, stroke(OUT, 5))

def spikes_along(cv, pts, size, col, every=5, side=-1):
    for j in range(2, len(pts) - 2, every):
        x, y = pts[j]; a = pts[j - 1]; b = pts[j + 1]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1
        nx, ny = dy / d * side * -1, -dx / d * side * -1
        if ny > 0: nx, ny = -nx, -ny
        q = poly([(x - dx / d * size * .55, y - dy / d * size * .55), (x + nx * size, y + ny * size), (x + dx / d * size * .55, y + dy / d * size * .55)])
        cv.drawPath(q, paint(col)); cv.drawPath(q, stroke(OUT, 5))

def horns(cv, kind, pal, t):
    if kind == "spikes":
        for dx, k in ((14, .85), (-6, 1.0)):
            p, _ = tube([(dx, -78), (dx - 30, -112), (dx - 70, -128), (dx - 96, -120)], 36 * k, 6)
            ink(cv, p, BONE, "#ffffff", "#c9b38f", ow=6, shade=.15)
    elif kind == "ram":
        for dx, k in ((18, .8), (-4, 1.0)):
            ctrl = [(dx + 50 * k * math.cos(a) * (1 - a / 9), -70 - 50 * k * math.sin(a) * (1 - a / 9) - 10) for a in [i * .55 for i in range(9)]]
            ctrl = [(x - 40, y + 0) for x, y in ctrl]
            p, pts = tube(ctrl, 40 * k, 10)
            ink(cv, p, "#d9b77c", "#f6e2b4", "#9c7a45", ow=6, shade=.12)
            for j in range(4, len(pts) - 3, 5):
                a = pts[j - 1]; b = pts[j + 1]; dx_, dy_ = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx_, dy_) or 1; w = (40 * k - 30 * k * j / len(pts)) / 2
                cv.drawLine(pts[j][0] - dy_ / d * w, pts[j][1] + dx_ / d * w, pts[j][0] + dy_ / d * w, pts[j][1] - dx_ / d * w, stroke("#9c7a45", 3))
    elif kind == "crystal":
        for i, (x, h, w) in enumerate([(-40, 90, 34), (-5, 140, 40), (35, 115, 36), (70, 80, 30), (-70, 60, 26)]):
            s = poly([(x - w / 2, -80), (x + w * .1, -80 - h), (x + w / 2, -80)])
            glow(cv, s, pal["glow"], 16, 150)
            g = skia.GradientShader.MakeLinear([skia.Point(x, -80), skia.Point(x, -80 - h)], [C(pal["base"]), C(pal["light"]), C("#ffffff")])
            cv.drawPath(s, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(s, stroke(OUT, 5))
            cv.drawPath(poly([(x - w * .1, -85), (x + w * .1, -80 - h + 8), (x + w * .25, -85)]), paint("#ffffff", 150))
    elif kind == "unicorn":
        base, tip = (100, -82), (175, -255)
        p, pts = tube([base, ((base[0] + tip[0]) / 2, (base[1] + tip[1]) / 2), tip], 46, 4, cap=False)
        g = skia.GradientShader.MakeLinear([skia.Point(*base), skia.Point(*tip)], [C("#ffd23f"), C("#fff3c4"), C("#ffffff")])
        glow(cv, p, "#fff3a6", 18, 160)
        cv.drawPath(p, skia.Paint(AntiAlias=True, Shader=g))
        for j in range(3, len(pts) - 3, 6):
            a = pts[j - 2]; b = pts[j + 2]; dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1; w = (46 - 42 * j / len(pts)) / 2
            cv.drawLine(pts[j][0] - dy / d * w, pts[j][1] + dx / d * w + 6, pts[j][0] + dy / d * w, pts[j][1] - dx / d * w - 6, stroke("#d99a1a", 4))
        cv.drawPath(p, stroke(OUT, 6))

def eyes(cv, kind, pal, baby, blink, t):
    k = 1.25 if baby else 1.0
    spots = [(45, -50, 1.0)] if kind != "three" else [(30, -40, .62), (70, -45, .62), (50, -78, .55)]
    for ex, ey, s in spots:
        rx, ry = 30 * k * s, 34 * k * s
        o = skia.Path(); o.addOval(skia.Rect(ex - rx, ey - ry, ex + rx, ey + ry))
        if kind == "red": glow(cv, o, "#ff2a2a", 18 * s, 220)
        if kind == "starry": glow(cv, o, "#9fe8ff", 14 * s, 160)
        cv.drawPath(o, paint("#ffffff")); cv.drawPath(o, stroke(OUT, 6 * s + 1))
        ix, iy, ir = ex + 9 * s, ey + 2 * s, 21 * k * s
        if kind == "rainbow":
            g = skia.GradientShader.MakeSweep(ix, iy, [C("#ff3f5a"), C("#ffd23f"), C("#7dff4a"), C("#46e5ff"), C("#8a4dff"), C("#ff3fd8"), C("#ff3f5a")])
            cv.drawCircle(ix, iy, ir, skia.Paint(AntiAlias=True, Shader=g))
        elif kind == "red":
            cv.drawCircle(ix, iy, ir, paint("#ff2a2a")); cv.drawPath(poly([(ix - 4, iy - ir * .8), (ix + 4, iy - ir * .8), (ix + 4, iy + ir * .8), (ix - 4, iy + ir * .8)]), paint("#4a0010"))
        elif kind == "starry":
            cv.drawCircle(ix, iy, ir, paint("#1a2a7a"))
            st = [(ix + ir * .62 * (1 if j % 2 == 0 else .42) * math.cos(-math.pi / 2 + j * math.pi / 5 + t), iy + ir * .62 * (1 if j % 2 == 0 else .42) * math.sin(-math.pi / 2 + j * math.pi / 5 + t)) for j in range(10)]
            cv.drawPath(poly(st), paint("#fff3a6"))
        else:
            cv.drawCircle(ix, iy, ir, paint(pal["eye"])); cv.drawCircle(ix + 2, iy, ir * .5, paint("#12051f"))
        if kind != "red":
            cv.drawCircle(ix - ir * .35, iy - ir * .4, ir * .32, paint("#ffffff")); cv.drawCircle(ix + ir * .4, iy + ir * .35, ir * .14, paint("#ffffff"))
        if blink:  # eyelid
            cv.drawPath(o, paint(pal["base"])); cv.drawLine(ex - rx, ey + 4, ex + rx, ey + 4, stroke(OUT, 6))
    # brow
    cv.drawPath(tube([(5, -88), (45, -96), (85, -82)], 16, 10)[0], paint(pal["dark"]))

def head(cv, d, pal, baby, pose):
    t = pose["t"]; mouth = pose.get("mouth", 0); blink = pose.get("blink", False)
    if d.get("horns") and d["horns"] != "unicorn": horns(cv, d["horns"], pal, t)
    frill = poly([(-45, -5), (-105, 0), (-60, 22)]); cv.drawPath(frill, paint(pal["accent"])); cv.drawPath(frill, stroke(OUT, 5))
    frill = poly([(-40, -40), (-100, -55), (-55, -12)]); cv.drawPath(frill, paint(pal["accent"])); cv.drawPath(frill, stroke(OUT, 5))
    if mouth > 0:  # lower jaw, rotated open
        jaw = rot([(35, 5), (120, 0), (178, 8), (172, 34), (110, 44), (40, 36)], math.radians(28 * mouth), 35, 10)
        cv.drawPath(poly([(35, 8), (190, -8)] + [jaw[2], jaw[1], jaw[0]]), paint("#3a0718"))
        ink(cv, smooth(jaw), pal["base"], None, pal["dark"], ow=7, shade=.15)
        for j in range(4): cv.drawPath(poly([(70 + j * 28, 2), (82 + j * 28, 20), (94 + j * 28, 2)]), paint("#ffffff"))
    skull = smooth([(-55, -20), (-30, -82), (40, -102), (100, -82), (168, -62), (198, -36), (192, -2) if mouth <= 0 else (196, -10), (150, 16) if mouth <= 0 else (150, 4), (60, 24) if mouth <= 0 else (60, 10), (-20, 26), (-55, 10)])
    ink(cv, skull, pal["base"], pal["light"], pal["dark"], ow=8, shade=.1)
    snout = smooth([(110, 0), (150, -10), (185, -6), (170, 14) if mouth <= 0 else (175, 4), (125, 18) if mouth <= 0 else (125, 8)])
    cv.drawPath(snout, paint(pal["belly"], 170))
    if mouth <= 0: cv.drawPath(smooth([(95, 14), (140, 10), (184, -4)], closed=False), stroke(OUT, 5))
    cv.drawOval(skia.Rect(162, -50, 180, -38), paint(OUT))
    if d.get("armor") == "knight":
        hel = smooth([(-40, -60), (0, -105), (70, -108), (120, -80), (110, -55), (30, -62)])
        g = skia.GradientShader.MakeLinear([skia.Point(0, -110), skia.Point(0, -50)], [C("#ffffff"), C("#c7cde6"), C("#7d86ad")])
        cv.drawPath(hel, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(hel, stroke(OUT, 6))
        for j in range(4): cv.drawCircle(-10 + j * 32, -76 + (j % 2) * 3, 4, paint(OUT))
    eyes(cv, d.get("eyes"), pal, baby, blink, t)
    if d.get("horns") == "unicorn": horns(cv, "unicorn", pal, t)
    return (195, 6 + 30 * mouth)

def armor_body(cv, kind, pal, body, t):
    if kind == "gold":
        plate = smooth([(55, -312), (140, -292), (165, -222), (128, -140), (48, -115), (18, -205)])
        g = skia.GradientShader.MakeLinear([skia.Point(20, -310), skia.Point(160, -120)], [C("#fff3c4"), C("#ffd23f"), C("#c98a12")])
        cv.drawPath(plate, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(plate, stroke(OUT, 7))
        for j in range(4): cv.drawPath(smooth([(30 + j * 4, -280 + j * 42), (95, -268 + j * 42), (150, -255 + j * 40)], closed=False), stroke("#c98a12", 5))
        sh = smooth([(-120, -300), (-30, -362), (60, -350), (20, -300), (-80, -265)])
        cv.drawPath(sh, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(sh, stroke(OUT, 7))
    elif kind == "knight":
        plate = smooth([(50, -312), (140, -292), (165, -222), (128, -140), (48, -118), (14, -205)])
        g = skia.GradientShader.MakeLinear([skia.Point(20, -310), skia.Point(160, -120)], [C("#ffffff"), C("#c7cde6"), C("#6f789e")])
        cv.drawPath(plate, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(plate, stroke(OUT, 7))
        for x, y in ((60, -280), (140, -270), (55, -150), (130, -160)): cv.drawCircle(x, y, 6, paint(OUT))
        for j in range(3): cv.drawPath(smooth([(28, -262 + j * 42), (95, -250 + j * 42), (158, -236 + j * 40)], closed=False), stroke("#6f789e", 6))
        cv.drawCircle(100, -250, 22, paint("#ff3f5a")); cv.drawCircle(100, -250, 22, stroke(OUT, 5)); cv.drawCircle(93, -257, 6, paint("#ffffff", 180))
    elif kind == "runes":
        a = int(170 + 85 * math.sin(t * 4))
        for path in ([(-120, -250), (-80, -290), (-40, -250), (-80, -210), (-120, -250)], [(-20, -310), (20, -330), (40, -290)], [(-150, -180), (-110, -200), (-100, -160)],
                     [(70, -260), (110, -250), (90, -210), (130, -200)], [(-40, -180), (0, -200), (-10, -150), (30, -160)]):
            pp = smooth(path, closed=False)
            pg = skia.Paint(AntiAlias=True, Color=C(pal["glow"], a), Style=skia.Paint.kStroke_Style, StrokeWidth=14, StrokeCap=skia.Paint.kRound_Cap, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8))
            cv.drawPath(pp, pg); cv.drawPath(pp, stroke("#ffffff", 5, a))
        for x, y in ((-80, -250), (90, -230), (-120, -170)): cv.drawCircle(x, y, 7, paint("#ffffff", a))

def diamond_spikes(cv, pts, pal):
    for j in range(2, len(pts) - 2, 6):
        x, y = pts[j]; h = 70 + 30 * math.sin(j)
        s = poly([(x - 22, y + 10), (x - 4, y - h), (x + 22, y + 10)])
        glow(cv, s, "#9fe8ff", 12, 150)
        g = skia.GradientShader.MakeLinear([skia.Point(x, y), skia.Point(x, y - h)], [C("#5cc4ff"), C("#e8fbff"), C("#ffffff")])
        cv.drawPath(s, skia.Paint(AntiAlias=True, Shader=g)); cv.drawPath(s, stroke(OUT, 5))

# ------------------------------------------------------------------ buddies
def buddy(cv, kind, pal, t):
    """Small rider sitting on the dragon's back; origin is the seat."""
    bob = math.sin(t * 4) * 3; cv.save(); cv.translate(0, bob)
    if kind == "knight":
        cv.drawPath(tube([(30, -40), (95, -150)], 8, 8)[0], paint("#9c7a45"))
        cv.drawPath(poly([(95, -150), (150, -140), (100, -118)]), paint("#ff3f5a")); cv.drawPath(poly([(95, -150), (150, -140), (100, -118)]), stroke(OUT, 4))
        b = smooth([(-28, 0), (-30, -50), (0, -66), (30, -50), (28, 0)]); ink(cv, b, "#c7cde6", "#ffffff", "#7d86ad", ow=6)
        h = skia.Path(); h.addCircle(0, -92, 32); ink(cv, h, "#c7cde6", "#ffffff", "#7d86ad", ow=6)
        cv.drawPath(poly([(-22, -96), (24, -96), (24, -86), (-22, -86)]), paint(OUT))
        cv.drawPath(smooth([(0, -124), (-30, -150), (-50, -120), (-20, -118)]), paint("#ff3f5a")); cv.drawPath(smooth([(0, -124), (-30, -150), (-50, -120), (-20, -118)]), stroke(OUT, 4))
        cv.drawCircle(20, -40, 11, paint("#c7cde6")); cv.drawCircle(20, -40, 11, stroke(OUT, 4))
    elif kind == "robot":
        cv.drawLine(0, -110, 0, -138, stroke(OUT, 5)); cv.drawCircle(0, -142, 9, paint("#ff3fd8")); cv.drawCircle(0, -142, 9, stroke(OUT, 4))
        b = skia.Path(); b.addRRect(skia.RRect.MakeRectXY(skia.Rect(-34, -50, 34, 4), 14, 14)); ink(cv, b, "#dfe3ff", "#ffffff", "#9aa0c8", ow=6)
        h = skia.Path(); h.addRRect(skia.RRect.MakeRectXY(skia.Rect(-40, -112, 40, -52), 18, 18)); ink(cv, h, "#dfe3ff", "#ffffff", "#9aa0c8", ow=6)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-28, -100, 28, -64), 10, 10), paint("#1a0b33"))
        for x in (-12, 12): cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x - 6, -92, x + 6, -74), 4, 4), paint("#46e5ff"))
    elif kind == "cat":
        b = smooth([(-30, 0), (-34, -45), (0, -60), (34, -45), (30, 0)]); ink(cv, b, "#ffad4a", "#ffd59a", "#d97a1a", ow=6)
        cv.drawPath(tube([(-28, -10), (-70, -30), (-75, -75), (-60, -95)], 14, 10)[0], paint("#ffad4a")); cv.drawPath(tube([(-28, -10), (-70, -30), (-75, -75), (-60, -95)], 14, 10)[0], stroke(OUT, 5))
        for s in (-1, 1): e = poly([(s * 10, -100), (s * 34, -138), (s * 38, -92)]); cv.drawPath(e, paint("#ffad4a")); cv.drawPath(e, stroke(OUT, 5))
        h = skia.Path(); h.addOval(skia.Rect(-42, -128, 42, -58)); ink(cv, h, "#ffad4a", "#ffd59a", "#d97a1a", ow=6)
        for x in (-15, 15): cv.drawOval(skia.Rect(x - 7, -104, x + 7, -86), paint(OUT)); cv.drawCircle(x - 2, -99, 3, paint("#ffffff"))
        cv.drawPath(poly([(-5, -80), (5, -80), (0, -74)]), paint("#ff6fa3"))
        for s in (-1, 1): cv.drawLine(s * 20, -76, s * 55, -80, stroke(OUT, 3)); cv.drawLine(s * 20, -72, s * 55, -66, stroke(OUT, 3))
    elif kind == "baby":
        cv.save(); cv.translate(10, 0); cv.scale(.26, .26)
        draw_dragon(cv, {"element": pal.get("name", "fire")}, 0, dict(t=t + 1.3), baby_override=True)
        cv.restore()
    cv.restore()

# ------------------------------------------------------------------ the dragon
def draw_dragon(cv, d, g, pose, baby_override=False):
    """Draw the dragon at the current origin. g is growth 0..1 (baby .. adult)."""
    t = pose["t"]; pal = dict(EL[d.get("element") or "egg"]); pal["name"] = d.get("element") or "fire"
    baby = baby_override or g < .5
    S = .62 + .38 * g; HS = (1.6 - .32 * g) if not baby_override else 1.6
    breath = math.sin(t * 2.4) * .018
    cv.save(); cv.scale(S, S * (1 + breath))
    sway = math.sin(t * 1.7) * .16
    flap = math.radians(6 + 22 * math.sin(t * 5.2)) if d.get("wings") else 0
    shoulder = (-30, -335)
    if d.get("wings"):
        cv.save(); cv.translate(shoulder[0] + 30, shoulder[1] - 12); cv.scale(.85, .85); wing(cv, d["wings"], pal, flap - .12, far=True, t=t); cv.restore()
    tail(cv, pal, d.get("tail"), sway, t)
    leg(cv, [(-115, -150), (-150, -60), (-125, -8)], 62, 44, pal, far=True)
    leg(cv, [(75, -160), (68, -70), (92, -8)], 52, 40, pal, far=True)
    # back + neck spikes / diamonds
    back = spline_pts([(-165, -235), (-110, -325), (0, -368), (90, -352), (130, -390), (150, -420)], 48)
    if d.get("armor") == "diamond": diamond_spikes(cv, back[:-8], pal)
    else: spikes_along(cv, back[:-6], 34, pal["accent"], every=5)
    neck, _ = tube([(90, -290), (135, -360), (152, -415)], 128, 104)
    ink(cv, neck, pal["base"], pal["light"], pal["dark"], ow=8, shade=.1)
    body = smooth([(-178, -205), (-132, -322), (0, -368), (122, -338), (178, -246), (142, -140), (30, -94), (-112, -108)])
    ink(cv, body, pal["base"], pal["light"], pal["dark"], ow=9, shade=.1)
    belly = smooth([(62, -318), (142, -292), (166, -220), (126, -136), (46, -112), (16, -202)])
    cv.drawPath(belly, paint(pal["belly"]))
    for j in range(5): cv.drawPath(smooth([(30 + j * 3, -290 + j * 38), (95, -278 + j * 38), (155, -262 + j * 36)], closed=False), stroke(tint(pal["belly"], .25), 4))
    cv.drawPath(belly, stroke(OUT, 6))
    nb = smooth([(125, -318), (165, -360), (185, -410), (165, -400), (145, -355)])
    cv.drawPath(nb, paint(pal["belly"]))
    if d.get("armor") in ("gold", "knight", "runes"): armor_body(cv, d["armor"], pal, body, t)
    thigh = skia.Path(); thigh.addOval(skia.Rect(-178, -262, -18, -72)); ink(cv, thigh, pal["base"], pal["light"], pal["dark"], ow=8, shade=.12)
    leg(cv, [(-90, -120), (-105, -45), (-70, -8)], 60, 46, pal)
    leg(cv, [(118, -178), (126, -82), (152, -8)], 56, 44, pal)
    if d.get("wings"):
        cv.save(); cv.translate(*shoulder); wing(cv, d["wings"], pal, flap, t=t); cv.restore()
    if d.get("buddy"):
        cv.save(); cv.translate(-60, -362); buddy(cv, d["buddy"], pal, t); cv.restore()
    hb = math.sin(t * 2.4 + .6) * 8
    cv.save(); cv.translate(155, -425 + hb); cv.scale(HS, HS); cv.rotate(-4 + 3 * math.sin(t * 1.3))
    mouth = head(cv, d, pal, baby, pose)
    M = cv.getTotalMatrix(); m = M.mapXY(*mouth); hm = M.mapXY(60, -40); em = M.mapXY(45, -50)
    cv.restore(); M = cv.getTotalMatrix()
    pt = lambda x, y: (M.mapXY(x, y).x(), M.mapXY(x, y).y())
    tip = pt(-470 + 0, -205)
    cv.restore()
    return dict(mouth=(m.x(), m.y()), head=(hm.x(), hm.y()), eye=(em.x(), em.y()), body=pt(0, -230), wing=pt(-200, -560),
                tail=pt(-420, -150), seat=pt(-60, -420), scale=S)

def draw_egg(cv, t, crack=0.0, wobble=0.0):
    """The Day 1 egg. Origin at its base."""
    cv.save(); cv.rotate(math.degrees(math.sin(t * 9) * .12 * wobble))
    egg = smooth([(0, -400), (120, -340), (165, -200), (140, -60), (0, 0), (-140, -60), (-165, -200), (-120, -340)])
    glow(cv, egg, "#c08cff", 40, 160)
    g = skia.GradientShader.MakeRadial(skia.Point(-50, -280), 360, [C("#ffffff"), C("#efe6ff"), C("#b9a2ee")])
    cv.drawPath(egg, skia.Paint(AntiAlias=True, Shader=g))
    cv.save(); cv.clipPath(egg, doAntiAlias=True)
    for x, y, r, c in ((-70, -300, 38, "#ff3fd8"), (60, -230, 50, "#46e5ff"), (-60, -130, 44, "#ffd23f"), (90, -90, 30, "#ff6a3d"), (20, -340, 22, "#7dff4a"), (-120, -200, 26, "#8a4dff")):
        cv.drawCircle(x, y, r, paint(c, 215)); cv.drawCircle(x - r * .3, y - r * .3, r * .3, paint("#ffffff", 120))
    zig = [(-150, -215), (-95, -180), (-50, -232), (0, -180), (45, -235), (95, -182), (150, -220)]
    n = int(len(zig) * crack)
    if n >= 2:
        pth = skia.Path(); pth.moveTo(*zig[0])
        for p in zig[1:n]: pth.lineTo(*p)
        glow_p = skia.Paint(AntiAlias=True, Color=C("#fff3a6", 230), Style=skia.Paint.kStroke_Style, StrokeWidth=26, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12))
        cv.drawPath(pth, glow_p); cv.drawPath(pth, stroke(OUT, 8)); cv.drawPath(pth, stroke("#fff3a6", 3))
    cv.restore()
    cv.drawPath(egg, stroke(OUT, 9))
    cv.restore()
