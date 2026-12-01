#!/usr/bin/env python3
"""Build QUARCCSUFFIX: a Caslon-style text face fitted to the Suffix Serif
references (SuffixSerif.png, SuffixSerifItalic.png, italicsSpacing.png).

Base design: Libre Caslon Text (SIL OFL 1.1, upstream/). It is the closest
open-licensed match to the reference design: the same '?', slanted '#',
crossed 'W', descending 'J', long-tailed 'Q' and swash italic. The cap
widths are within about 1% of the reference. The reference was measured
glyph by glyph against it. These are the differences, and how this script
removes them:

  * Lowercase: x-height is ~0.88 of Libre Caslon's (relative to the caps), but
    ascender and descender extensions keep their length; glyphs are ~0.88 as
    wide.  -> lowercase is remapped vertically in three zones (descender /
    x-height / ascender, blended smoothly) and condensed horizontally.
  * Weight: reference stems are ~10% lighter.  The lowercase gets this from
    the condensing; caps, figures and symbols are extrapolated slightly below
    the upstream wght=400 master (to wght 340).
  * Bold / Bold Italic (no reference): the same reshaping applied to the
    upstream wght=700 master, caps etc. interpolated at wght 600 so they are
    lightened in the same proportion as in the Regular (~0.89x stems).
    Spacing tables are shared with the Regular / Italic.
  * Figures: the reference uses oldstyle figures by default.  Default and
    oldstyle figure outlines are swapped, and `onum` is re-tagged `lnum`.
    Its oldstyle 1 is a short serifed I, built here from the I.
  * Hyphen: longer and thinner in the reference.
  * Italic s_t / s_p swash ligatures move from `liga` to `dlig` only.
  * Spacing: the reference is looser than Libre Caslon and kerns less
    (especially the italic).  Side bearings are opened per glyph class and
    kerning is scaled down; values below were least-squares fitted to the
    ink gaps measured in the reference images.

Usage:  python QUARCCSUFFIX/build.py            (writes QUARCCSUFFIX/fonts/)
WOFF2 files are written when the `brotli` module is importable.
"""
import math
import os
import sys
import unicodedata

from fontTools.agl import toUnicode
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib import instancer

HERE = os.path.dirname(os.path.abspath(__file__))
FAMILY = "QUARCCSUFFIX"

STYLES = {
    "Regular": {
        "src": "upstream/LibreCaslonText[wght].ttf",
        "italic": False,
        # lowercase geometry
        "sx": 0.88,          # horizontal scale
        "a": 0.884,          # baseline .. x-height
        "b": 1.00,           # above x-height (ascenders)
        "c": 1.05,           # below baseline (descenders)
        # upstream weight used for the lowercase, and for caps / figures /
        # symbols (below 400 = extrapolated lighter than the upstream master)
        "wght": 400, "cap_wght": 340,
        # spacing, in font units (UPM 2000) added to EACH side of a glyph:
        # a value per class plus a per-character correction (inherited by
        # accented forms, e.g. Y -> Yacute); kerning is multiplied by "kern".
        "space": {"lower": 26, "upper": 26, "digit": 4, "punct": -19},
        "glyph": {
            "b": -19, "c": 13, "d": -12, "e": -10, "f": 18, "g": 25, "h": 25,
            "k": 37, "o": -13, "p": -27, "r": -12, "s": -17, "u": -20,
            "w": -10, "x": -16,
            "B": 11, "D": -23, "E": -18, "F": -23, "G": -38, "H": 42, "I": -12,
            "J": 12, "L": 18, "N": -19, "O": -9, "P": -30, "R": -39, "S": -11,
            "T": 27, "V": 15, "W": 21, "Y": 48, "Z": 26,
            "2": -17, "4": 14, "5": -16, "6": 14, "7": 15, "8": -16,
            "!": -14, "#": -15, "$": 18, "%": 12, "*": 12, ",": -38, "-": 11,
            ".": -35, "/": -24, ":": -25, ";": -33, ">": 31, "@": 19, "[": 19,
            "^": 9, "{": 41,
        },
        "kern": 0.95,
        # oldstyle 1 = I at oldstyle-figure height, condensed; hyphen (x, y)
        "one_from_I": 0.95, "one_height": 1050,
        "hyphen": (1.25, 0.68),
    },
    "Italic": {
        "src": "upstream/LibreCaslonText-Italic[wght].ttf",
        "italic": True,
        "sx": 0.89,
        "a": 0.905,
        "b": 1.00,
        "c": 1.06,
        "wght": 400, "cap_wght": 340,
        "space": {"lower": 59, "upper": 122, "digit": 47, "punct": 28},
        "glyph": {
            "a": -14, "b": -36, "d": -10, "e": 14, "l": 23, "p": -18, "r": -31,
            "s": 36, "v": -13, "w": -9, "x": 25, "z": 52,
            "A": -33, "B": 21, "C": -32, "D": 60, "E": 20, "F": -43, "G": -43,
            "L": -28, "M": 21, "N": -9, "O": -34, "P": 18, "R": -25, "T": 18,
            "U": 45, "V": -24, "W": 45, "X": 21, "Y": 34, "Z": -41,
            "1": -33, "2": -27, "3": 46, "4": 51, "5": -15, "7": 9, "8": -15,
            "9": -11,
            "#": 14, "$": 9, "%": 60, ",": -60, ".": -60, "/": 60, ":": -28,
            ";": 24, "<": -18, ">": -60, "?": 57, "@": 20, "^": -60,
        },
        "kern": 0.60,
        "one_from_I": 0.75, "one_height": 1063,
        "hyphen": (1.25, 0.68),
    },
}
STYLES["Bold"] = {**STYLES["Regular"], "wght": 700, "cap_wght": 600}
STYLES["Bold Italic"] = {**STYLES["Italic"], "wght": 700, "cap_wght": 600}

SMALL_SUFFIXES = ("sups", "sinf", "subs", "numr", "dnom", "ordn", "superior",
                  "inferior", "numerator", "denominator")
DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven",
          "eight", "nine"]


# --- glyph classes ---------------------------------------------------------------
def glyph_class(name, rev_cmap):
    """(class, base character) for geometry and spacing.  class is
    lower / upper / digit / punct; base character is the unaccented
    character for single-character glyphs (Yacute -> Y), else None."""
    parts = name.split(".")
    base, suffixes = parts[0], parts[1:]
    if any(s in SMALL_SUFFIXES for s in suffixes):
        return "punct", None     # superiors, numerators...: leave as drawn

    def char_of(n):
        if n in rev_cmap:
            return chr(rev_cmap[n])
        u = toUnicode(n)
        return u if len(u) == 1 else None

    chars = []
    for comp in base.split("_"):
        ch = char_of(comp)
        if ch is None and len(comp) > 1 and comp in ("fi", "fl", "ff", "ffi", "ffl", "st", "ct"):
            ch = "f"
        if ch is None and comp in ("dotlessi", "dotlessj", "idotless", "jdotless"):
            ch = "i"
        chars.append(ch)
    if not chars or any(c is None for c in chars):
        return "punct", None
    root = None
    if len(chars) == 1 and base not in ("fi", "fl", "ff", "ffi", "ffl", "st", "ct"):
        root = unicodedata.normalize("NFD", chars[0])[0]
    cats = {unicodedata.category(c) for c in chars}
    if cats <= {"Ll"}:
        return "lower", root
    if cats <= {"Lu", "Lt"}:
        return "upper", root
    if cats <= {"Nd"}:
        return "digit", root
    return "punct", root


# --- geometry ---------------------------------------------------------------------
def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def make_vmap(xh, a, b, c, band=80):
    """Monotone y-mapping: slope c below the baseline, a up to the x-height,
    b above it; slopes blend over `band` units just outside each zone so that
    the baseline and x-height lines map exactly (0 -> 0, xh -> a*xh)."""
    def integ(lo_slope, hi_slope, start, y):
        # integral of the blended slope from `start` to start+y (0<=y)
        n = 16
        if y <= 0:
            return 0.0
        h = y / n
        tot = 0.0
        for i in range(n):
            t = (i + 0.5) * h / band
            tot += (lo_slope + (hi_slope - lo_slope) * smoothstep(t)) * h
        return tot

    def F(y):
        if y >= xh:
            d = y - xh
            if d <= band:
                return a * xh + integ(a, b, xh, d)
            return a * xh + integ(a, b, xh, band) + b * (d - band)
        if y >= 0:
            return a * y
        d = -y
        if d <= band:
            return -integ(a, c, 0, d)
        return -(integ(a, c, 0, band) + c * (d - band))
    return F


def transform_recording(rec, fn):
    out = []
    for op, args in rec:
        if op in ("closePath", "endPath"):
            out.append((op, args))
        else:
            out.append((op, tuple(None if p is None else fn(p) for p in args)))
    return out


def lerp_recording(r0, r1, w):
    """r0 + w * (r0 - r1)  (w > 0 extrapolates away from r1)."""
    out = []
    for (op0, a0), (op1, a1) in zip(r0, r1):
        if op0 != op1 or len(a0) != len(a1):
            raise ValueError("upstream masters are not point-compatible")
        if op0 in ("closePath", "endPath"):
            out.append((op0, a0))
        else:
            out.append((op0, tuple(None if p is None or q is None else
                                   (p[0] + w * (p[0] - q[0]), p[1] + w * (p[1] - q[1]))
                                   for p, q in zip(a0, a1))))
    return out


def replay(rec, pen):
    for op, args in rec:
        getattr(pen, op)(*args)


# --- OpenType tables --------------------------------------------------------------
def iter_subtables(table, types):
    if not table or not table.table.LookupList:
        return
    for lk in table.table.LookupList.Lookup:
        for st in lk.SubTable:
            t = lk.LookupType
            if t == (9 if table.tableTag == "GPOS" else 7):
                t, st = st.ExtensionLookupType, st.ExtSubTable
            if t in types:
                yield t, st


def scale_kerning(font, k):
    def sc(v):
        if v is None:
            return
        for attr in ("XAdvance", "XPlacement"):
            if getattr(v, attr, None):
                setattr(v, attr, round(getattr(v, attr) * k))
    for _, st in iter_subtables(font.get("GPOS"), {2}):
        if st.Format == 1:
            for ps in st.PairSet:
                for pvr in ps.PairValueRecord:
                    sc(pvr.Value1); sc(pvr.Value2)
        elif st.Format == 2:
            for c1 in st.Class1Record:
                for c2 in c1.Class2Record:
                    sc(c2.Value1); sc(c2.Value2)


def transform_anchors(font, fn_by_glyph):
    """Move base/ligature anchors with their glyph's transformation."""
    def fix(anchor, g):
        if anchor is None or g not in fn_by_glyph:
            return
        x, y = fn_by_glyph[g]((anchor.XCoordinate, anchor.YCoordinate))
        anchor.XCoordinate, anchor.YCoordinate = round(x), round(y)
        if anchor.Format == 3:
            anchor.Format = 1
            anchor.XDeviceTable = anchor.YDeviceTable = None
    for t, st in iter_subtables(font.get("GPOS"), {4, 5, 6}):
        if t == 4:
            for g, rec in zip(st.BaseCoverage.glyphs, st.BaseArray.BaseRecord):
                for a in rec.BaseAnchor:
                    fix(a, g)
        elif t == 5:
            for g, lig in zip(st.LigatureCoverage.glyphs, st.LigatureArray.LigatureAttach):
                for comp in lig.ComponentRecord:
                    for a in comp.LigatureAnchor:
                        fix(a, g)
        elif t == 6:
            for g, rec in zip(st.Mark2Coverage.glyphs, st.Mark2Array.Mark2Record):
                for a in rec.Mark2Anchor:
                    fix(a, g)
        for g, rec in (zip(st.MarkCoverage.glyphs, st.MarkArray.MarkRecord) if t in (4, 5)
                       else zip(st.Mark1Coverage.glyphs, st.Mark1Array.MarkRecord)):
            fix(rec.MarkAnchor, g)


def retag(font, old, new):
    for tag in ("GSUB", "GPOS"):
        t = font.get(tag)
        if not t or not t.table.FeatureList:
            continue
        for fr in t.table.FeatureList.FeatureRecord:
            if fr.FeatureTag == old:
                fr.FeatureTag = new


def demote_swash_ligatures(font):
    """Upstream italic turns every s+t / s+p into a swash ligature by default.
    Keep those for `dlig` only; f-ligatures stay in `liga`."""
    g = font["GSUB"].table
    used = {}
    for fr in g.FeatureList.FeatureRecord:
        for li in fr.Feature.LookupListIndex:
            used.setdefault(li, set()).add(fr.FeatureTag)
    for li, tags in used.items():
        if tags != {"liga"}:
            continue
        lk = g.LookupList.Lookup[li]
        for st in lk.SubTable:
            if lk.LookupType == 7:
                st = st.ExtSubTable
            if hasattr(st, "ligatures"):
                for first in list(st.ligatures):
                    st.ligatures[first] = [l for l in st.ligatures[first]
                                           if not l.LigGlyph.startswith(("s_", "c_", "e_"))]
                    if not st.ligatures[first]:
                        del st.ligatures[first]


def set_names(font, style):
    name = font["name"]
    old = {r.nameID: r.toUnicode() for r in name.names if r.platformID == 3}
    copyright_ = old.get(0, "")
    if FAMILY not in copyright_:
        copyright_ += (f" {FAMILY} is a modified version of Libre Caslon Text"
                       " (lowercase proportions, weight, figures and spacing).")
    ps = f"{FAMILY}-{style.replace(' ', '')}"
    version = "Version 1.000"
    keep = {0: copyright_, 1: FAMILY, 2: style, 3: f"1.000;{ps}",
            4: f"{FAMILY} {style}", 5: version, 6: ps,
            8: "", 9: (old.get(9, "") + "; QUARCCSUFFIX modification").strip("; "),
            13: old.get(13, ""), 14: old.get(14, "")}
    name.names = []
    for nid, s in keep.items():
        if s:
            name.setName(s, nid, 3, 1, 0x409)
            name.setName(s, nid, 1, 0, 0)
    for t in ("STAT", "fvar", "avar", "DSIG", "MVAR", "HVAR", "gvar", "cvar"):
        if t in font:
            del font[t]
    os2 = font["OS/2"]
    os2.achVendID = "NONE"
    italic, bold = "Italic" in style, "Bold" in style
    os2.usWeightClass = 700 if bold else 400
    os2.fsSelection = ((os2.fsSelection & ~0b1100001)
                       | (1 if italic else 0) | (0b100000 if bold else 0)
                       | (0b1000000 if not (italic or bold) else 0))
    font["head"].macStyle = (0b10 if italic else 0) | (1 if bold else 0)


# --- main build --------------------------------------------------------------------
def build(style, cfg, outdir):
    src = os.path.join(HERE, cfg["src"])
    f400 = instancer.instantiateVariableFont(TTFont(src), {"wght": 400})
    f700 = instancer.instantiateVariableFont(TTFont(src), {"wght": 700})
    font = f700 if cfg["wght"] == 700 else f400
    if cfg["wght"] not in (400, 700):
        raise ValueError("wght must be 400 or 700 (the upstream masters)")
    order = font.getGlyphOrder()
    rev_cmap = {}
    for u, g in sorted(font.getBestCmap().items(), reverse=True):
        rev_cmap[g] = u
    gs4, gs7 = f400.getGlyphSet(), f700.getGlyphSet()
    glyf, hmtx = font["glyf"], font["hmtx"]
    os2 = font["OS/2"]
    xh = f400["OS/2"].sxHeight
    slant = math.tan(math.radians(-font["post"].italicAngle)) if cfg["italic"] else 0.0
    F = make_vmap(xh, cfg["a"], cfg["b"], cfg["c"])

    # 1. oldstyle figures by default: swap outlines + metrics, onum -> lnum
    records, advances = {}, {}
    for g in order:
        r4, r7 = DecomposingRecordingPen(gs4), DecomposingRecordingPen(gs7)
        gs4[g].draw(r4); gs7[g].draw(r7)
        records[g] = (r4.value, r7.value)
        advances[g] = (f400["hmtx"][g][0], f700["hmtx"][g][0])
    for d in DIGITS:
        o = d + ".oldstyle"
        if d in records and o in records:
            records[d], records[o] = records[o], records[d]
            advances[d], advances[o] = advances[o], advances[d]
    retag(font, "onum", "lnum")

    # 1b. reference-specific shapes: the oldstyle 1 is a short serifed I, and
    #     the hyphen is longer and thinner. Scaled in the upright frame.
    def reshape(rec, sxx, syy, cx=0.0, cy=0.0, dx=0.0):
        def fn(p):
            x, y = p
            u = x - y * slant
            ny = cy + (y - cy) * syy
            return (cx + (u - cx) * sxx + ny * slant + dx, ny)
        return transform_recording(rec, fn)

    if "I" in records and "one" in records:
        k, sy = cfg["one_from_I"], cfg["one_height"] / os2.sCapHeight
        records["one"] = tuple(reshape(r, k, sy) for r in records["I"])
        advances["one"] = tuple(round(a * k) for a in advances["I"])
    hx, hy = cfg["hyphen"]
    for g in order:
        if g.split(".")[0] in ("hyphen", "uni00AD", "softhyphen", "uni2010", "uni2011"):
            bp = BoundsPen(None)
            replay(records[g][0], bp)
            if not bp.bounds:
                continue
            x0, y0, x1, y1 = bp.bounds
            cy = (y0 + y1) / 2
            cx = (x0 + x1) / 2 - cy * slant
            grow = (x1 - x0) * (hx - 1)
            records[g] = tuple(reshape(r, hx, hy, cx, cy, grow / 2) for r in records[g])
            advances[g] = tuple(round(a + grow) for a in advances[g])

    # 2. geometry + spacing per glyph
    info = {g: glyph_class(g, rev_cmap) for g in order}
    for i, d in enumerate(DIGITS):
        info[d] = info[d + ".oldstyle"] = ("digit", str(i))
    classes = {g: c for g, (c, _) in info.items()}
    fn_by_glyph = {}
    sx = cfg["sx"]
    for g in order:
        cls = classes[g]
        r4, r7 = records[g]
        adv4, adv7 = advances[g]
        root = info[g][1]
        sp = cfg["space"][cls] + cfg["glyph"].get(root, 0) if adv4 else 0
        # position between the upstream masters: 0 = wght 400, 1 = wght 700
        t = ((cfg["wght"] if cls == "lower" else cfg["cap_wght"]) - 400) / 300
        rec = lerp_recording(r4, r7, -t)
        adv = adv4 + t * (adv7 - adv4)
        if cls == "lower":
            def fn(p, sp=sp):
                x, y = p
                ny = F(y)
                return (sx * (x - y * slant) + ny * slant + sp, ny)
            rec = transform_recording(rec, fn)
            adv = sx * adv
        else:
            def fn(p, sp=sp):
                return (p[0] + sp, p[1])
            rec = transform_recording(rec, fn)
        fn_by_glyph[g] = fn
        pen = TTGlyphPen(None)
        replay(rec, pen)
        glyph = pen.glyph(dropImpliedOnCurves=False)
        glyph.recalcBounds(glyf)
        glyf[g] = glyph
        new_adv = max(0, round(adv + 2 * sp)) if adv4 else 0
        lsb = glyph.xMin if hasattr(glyph, "xMin") and glyph.numberOfContours else 0
        hmtx[g] = (new_adv, lsb)

    removeOverlaps(font)
    for g in order:                       # keep lsb == xMin after cleanup
        gl = glyf[g]
        hmtx[g] = (hmtx[g][0], gl.xMin if gl.numberOfContours else 0)
    transform_anchors(font, fn_by_glyph)
    scale_kerning(font, cfg["kern"])
    demote_swash_ligatures(font)

    os2.sxHeight = round(cfg["a"] * xh)
    os2.recalcAvgCharWidth(font)
    set_names(font, style)
    for t in ("fpgm", "prep", "cvt ", "hdmx", "LTSH", "VDMX"):
        if t in font:
            del font[t]

    os.makedirs(os.path.join(outdir, "ttf"), exist_ok=True)
    path = os.path.join(outdir, "ttf", f"{FAMILY}-{style.replace(' ', '')}.ttf")
    font.save(path)
    print("wrote", path)
    try:
        import brotli  # noqa: F401
        os.makedirs(os.path.join(outdir, "webfonts"), exist_ok=True)
        wf = TTFont(path)
        wf.flavor = "woff2"
        wpath = os.path.join(outdir, "webfonts", f"{FAMILY}-{style.replace(' ', '')}.woff2")
        wf.save(wpath)
        print("wrote", wpath)
    except ImportError:
        print("brotli not installed: skipped woff2")
    return path


def main():
    outdir = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fonts")
    for style, cfg in STYLES.items():
        build(style, cfg, outdir)


if __name__ == "__main__":
    main()
