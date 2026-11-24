"""Добавляет кириллицу во все исходники Allo: 48 мастеров и 18 статических начертаний.

Allo сделан из Inter, а у Inter кириллица есть. Поэтому буквы, которые у Inter совпадают с
латиницей (А, В, Е, о, р…), становятся ссылками на латинские глифы Allo: так они наследуют все
правки Allo и его кернинг. Остальные (Б, Д, Ж, Л, Я…) берутся контуром из Inter в той же точке
осей, что и мастер, и получают скругление углов по оси ROND тем же правилом, что у Allo:
выпуклый угол между двумя прямыми, радиус из буквы E этого же мастера, не больше половины
стороны (поэтому при ROND 100 концы штрихов становятся полукругами). Структура точек одна во
всех мастерах — иначе переменный шрифт не соберётся.

Запуск из корня: python scripts/add_cyrillic.py  (повторный запуск пересобирает кириллицу заново)
"""
import math
import re
from pathlib import Path

import ufoLib2
from fontTools.designspaceLib import DesignSpaceDocument
from fontTools.pens.basePen import BasePen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
INTER = TTFont(ROOT / "sources/inter/InterVariable.ttf")
CHARS = ("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
         "ЄєІіЇїҐґЎўЈјЅѕ")  # № у Allo уже есть
# У Inter эти буквы — та же латиница (проверено сравнением контуров).
SAME = dict(zip("АВЕЁМНОРСТХаеёорсухІіЇїЈјЅѕ", "ABEËMHOPCTXaeëopcyxIiÏïJjSs"))
SLANT = math.tan(math.radians(9))   # наклон Oblique у Allo
INTER_CMAP = INTER.getBestCmap()
# Allo кладёт 580 на месте полужирного (600 у пользователя), Inter считает в пользовательских.
USER_WGHT = {100: 100, 400: 400, 580: 600, 900: 900}
STATIC_WGHT = dict(Thin=100, ExtraLight=200, Light=300, Regular=400, Medium=500, SemiBold=600,
                   Bold=700, ExtraBold=800, Black=900)


class _Cubic(BasePen):
    """Контур TrueType → узлы с кубическими кривыми. Квадратичная кривая поднимается до
    кубической точно (BasePen делает это сам), поэтому форма Inter не меняется."""
    def __init__(self):
        super().__init__(None)
        self.contours = []

    def _moveTo(self, p):
        self.cur = [(p, None)]

    def _lineTo(self, p):
        self.cur.append((p, None))

    def _curveToOne(self, a, b, p):
        self.cur.append((p, (a, b)))

    def _closePath(self):
        c = self.cur
        if len(c) > 1 and c[-1][0] == c[0][0]:
            c[0] = (c[0][0], c[-1][1])       # последний узел совпал с первым: его входящий отрезок
            c.pop()
        else:
            c[0] = (c[0][0], None)           # закрывающий отрезок — прямая
        self.contours.append(c)

    _endPath = _closePath


_cache = {}


def inter_glyphs(opsz, wght):
    """Контуры Inter в точке осей. opsz ниже 14 у Inter нет: продолжаем ось линейно от 14 и 32
    (оптическая ось Allo устроена так же — проверено на H, n, o при 9)."""
    key = (opsz, wght)
    if key not in _cache:
        def at(o):
            gs = instantiateVariableFont(INTER, {"opsz": o, "wght": wght}).getGlyphSet()
            out = {}
            for ch in CHARS + "Hn":
                name = INTER_CMAP[ord(ch)]
                rec = DecomposingRecordingPen(gs)
                gs[name].draw(rec)
                pen = _Cubic()
                rec.replay(pen)
                out[ch] = (pen.contours, gs[name].width)
            return out
        if opsz >= 14:
            _cache[key] = at(opsz)
        else:
            a, b, k = at(14), at(32), (14 - opsz) / 18
            def mix(p, q):
                return p[0] + (p[0] - q[0]) * k, p[1] + (p[1] - q[1]) * k
            res = {}
            for ch, (ca, wa) in a.items():
                cb, wb = b[ch]
                res[ch] = ([[(mix(p, q), None if c is None else (mix(c[0], d[0]), mix(c[1], d[1])))
                             for (p, c), (q, d) in zip(xa, xb)] for xa, xb in zip(ca, cb)],
                           wa + (wa - wb) * k)
            _cache[key] = res
    return _cache[key]


def _area(contour):
    pts = [p for p, _ in contour]
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))


def corners(contours):
    """Какие узлы скругляем: выпуклый угол между двумя прямыми. Решается один раз по
    опорному мастеру, чтобы во всех мастерах точки совпадали по числу и порядку."""
    out = []
    for c in contours:
        sign = 1 if _area(c) > 0 else -1
        mine = set()
        n = len(c)
        for i in range(n):
            if c[i][1] is not None or c[(i + 1) % n][1] is not None:
                continue
            p0, p, p1 = c[i - 1][0], c[i][0], c[(i + 1) % n][0]
            ax, ay, bx, by = p[0] - p0[0], p[1] - p0[1], p1[0] - p[0], p1[1] - p[1]
            cross = ax * by - ay * bx
            la, lb = math.hypot(ax, ay), math.hypot(bx, by)
            if la and lb and cross * sign > 0 and abs(cross) / (la * lb) > 0.17:   # не почти прямая
                mine.add(i)
        out.append(mine)
    return out


def rounded(contours, which, radius, dx):
    """Контуры с углами `which`, скруглёнными радиусом `radius`, сдвинутые на dx."""
    result = []
    for c, mine in zip(contours, which):
        n, pts = len(c), []
        for i, (p, ctrl) in enumerate(c):
            if ctrl:
                pts += [(ctrl[0], None), (ctrl[1], None)]
            if i not in mine:
                pts.append((p, "curve" if ctrl else "line"))
                continue
            p0, p1 = c[i - 1][0], c[(i + 1) % n][0]
            la, lb = math.dist(p0, p), math.dist(p, p1)
            ua = ((p[0] - p0[0]) / la, (p[1] - p0[1]) / la)
            ub = ((p1[0] - p[0]) / lb, (p1[1] - p[1]) / lb)
            turn = math.acos(max(-1, min(1, ua[0] * ub[0] + ua[1] * ub[1])))
            d, cap = radius * math.tan(turn / 2), 0.5 * min(la, lb)
            # Упёрлись в половину стороны — дуга становится кругом, как у Allo на концах штрихов.
            ratio = 0.552 if d > cap else 0.739
            d = max(min(d, cap), 0.004)           # при ROND 0 точки вырождены, но они есть
            a = (p[0] - ua[0] * d, p[1] - ua[1] * d)
            b = (p[0] + ub[0] * d, p[1] + ub[1] * d)
            pts += [(a, "line"),
                    ((a[0] + ua[0] * d * ratio, a[1] + ua[1] * d * ratio), None),
                    ((b[0] - ub[0] * d * ratio, b[1] - ub[1] * d * ratio), None),
                    (b, "curve")]
        result.append([((x + dx, y), t) for (x, y), t in pts])
    return result


def e_radius(font):
    """Радиус угла в этом исходнике: самый большой угол буквы E (остальные упираются в штрих)."""
    best = 0
    for c in font["E"].contours:
        pts = list(c)
        for i, p in enumerate(pts):
            a = pts[i - 3]
            if p.type == "curve" and a.type and pts[i - 1].type is None and pts[i - 2].type is None:
                best = max(best, math.dist((a.x, a.y), (p.x, p.y)) / math.sqrt(2))
    return best


def side(font, glyph):
    xs = [p.x for c in font[glyph].contours for p in c if p.type]
    return min(xs), font[glyph].width - max(xs)


def inter_side(contours, width):
    xs = [p[0] for c in contours for p, _ in c]
    return min(xs), width - max(xs)


def add(font, opsz, wght, which, oblique=False):
    src = inter_glyphs(opsz, wght)
    radius = e_radius(font)
    cmap = {u: g.name for g in font for u in g.unicodes}
    # Поля Allo уже, чем у Inter: переносим разницу, измеренную на H (прописные) и n (строчные).
    shift = {}
    for ch in "Hn":
        (al, ar), (il, ir) = side(font, ch), inter_side(*src[ch])
        shift[ch] = (al - il, ar - ir)
    groups = font.groups
    for ch in CHARS:
        name = INTER_CMAP[ord(ch)]
        if name in font:
            del font[name]
        g = font.newGlyph(name)
        g.unicodes = [ord(ch)]
        if ch in SAME:
            base = cmap[ord(SAME[ch])]
            g.width = font[base].width
            g.components.append(ufoLib2.objects.Component(base))
            # Кернинг латинской пары достаётся и кириллической: А в тех же группах, что A.
            for members in groups.values():
                if base in members and name not in members:
                    members.append(name)
            continue
        contours, width = src[ch]
        dl, dr = shift["H" if ch.isupper() else "n"]
        g.width = round(width + dl + dr)
        pen = g.getPointPen()
        for c in rounded(contours, which[ch], radius, dl):
            pen.beginPath()
            for (x, y), t in c:
                if oblique:   # Allo наклоняет вокруг середины строчных
                    x += (y - 559) * SLANT
                pen.addPoint((round(x, 3), round(y, 3)), t)
            pen.endPath()
    order = font.lib.get("public.glyphOrder")
    if order is not None:
        order[:] = [n for n in order if n not in set(INTER_CMAP[ord(c)] for c in CHARS)] + \
                   [INTER_CMAP[ord(c)] for c in CHARS]
    fea = font.features.text
    if "languagesystem cyrl" not in fea:
        font.features.text = re.sub(r"(languagesystem latn dflt;\n)", r"\1languagesystem cyrl dflt;\n", fea, count=1)


def main():
    ref = inter_glyphs(14, 400)
    which = {ch: corners(ref[ch][0]) for ch in CHARS if ch not in SAME}
    ds = DesignSpaceDocument.fromfile(ROOT / "sources/Allo.designspace")
    for path in sorted({s.path for s in ds.sources}):
        m = re.search(r"opsz(\d+)-wght(\d+)", path)
        font = ufoLib2.Font.open(path)
        add(font, int(m[1]), USER_WGHT[int(m[2])], which)
        font.save()
        print(Path(path).name)
    for path in sorted((ROOT / "sources/static").glob("*.ufo")):
        weight = path.stem.removeprefix("Allo-").removesuffix("Oblique") or "Regular"
        font = ufoLib2.Font.open(path)
        add(font, 14, STATIC_WGHT[weight], which, oblique=path.stem.endswith("Oblique"))
        font.save()
        print(path.name)


if __name__ == "__main__":
    main()
