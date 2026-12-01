# QUARCCSUFFIX

A Caslon-style text face (Regular, Italic, Bold, Bold Italic) fitted to the Suffix Serif
references in the repo root (`SuffixSerif.png`, `SuffixSerifItalic.png`,
`italicsSpacing.png`). It is separate from Lora and Leaopra: nothing in
`sources/`, `fonts/` or the Makefile is used or changed.

![proof](proof.png)

## Files

| Path | What |
| --- | --- |
| `fonts/ttf/QUARCCSUFFIX-Regular.ttf`, `-Italic.ttf`, `-Bold.ttf`, `-BoldItalic.ttf` | desktop fonts |
| `fonts/webfonts/*.woff2` | web fonts |
| `build.py` | builds everything above from `upstream/` |
| `upstream/` | Libre Caslon Text variable fonts + their OFL licence (the base design) |
| `proof.png` | reference (left) vs QUARCCSUFFIX (right), plus a text sample |

## How it was made

Libre Caslon Text (SIL OFL) is the closest open-licensed design to the
references. It has the same `?`, slanted `#`, crossed `W`, descending `J`,
long `Q` tail and swash italic. `build.py` then corrects what was measured
to differ, glyph by glyph, against the reference images:

- **Lowercase**: x-height 0.88x (roman) / 0.905x (italic) relative to the caps,
  ascenders/descenders kept full length, glyphs 0.88x / 0.89x as wide.
- **Weight**: stems ~10% lighter, matching the reference to about 0.1 px.
- **Figures**: oldstyle by default. Use `font-variant-numeric: lining-nums`
  (`lnum`) or `tabular-nums` (`tnum`) for lining figures. The oldstyle `1`
  is a short serifed I, as in the reference.
- **Hyphen**: longer and thinner.
- **Spacing**: side bearings and kerning were least-squares fitted to every
  letter gap in the references. The remaining error is under 1 px at the
  reference size (median 10 units roman, 20 units italic, at 2000 UPM).
  The italic is noticeably looser than Libre Caslon's, as in the reference.
- Italic `st`/`sp` swash ligatures only appear with `dlig`. The f-ligatures
  stay on by default.
- **Bold / Bold Italic**: the references show no bold, so these are derived.
  They apply the same lowercase reshaping to Libre Caslon's wght 700 master.
  Caps, figures and symbols are interpolated at wght 600, which lightens them
  in the same proportion as in the Regular. They share the Regular / Italic
  spacing tables.

The tuning values are the `STYLES` table at the top of `build.py`.

## Rebuild

```sh
venv/Scripts/python.exe QUARCCSUFFIX/build.py      # Windows venv
# WOFF2 output needs: pip install brotli
```

## Web use

```css
@font-face { font-family: "QUARCCSUFFIX"; src: url(QUARCCSUFFIX-Regular.woff2) format("woff2"); font-style: normal; font-weight: 400; }
@font-face { font-family: "QUARCCSUFFIX"; src: url(QUARCCSUFFIX-Italic.woff2) format("woff2"); font-style: italic; font-weight: 400; }
@font-face { font-family: "QUARCCSUFFIX"; src: url(QUARCCSUFFIX-Bold.woff2) format("woff2"); font-style: normal; font-weight: 700; }
@font-face { font-family: "QUARCCSUFFIX"; src: url(QUARCCSUFFIX-BoldItalic.woff2) format("woff2"); font-style: italic; font-weight: 700; }
```

## License

SIL Open Font License 1.1 (`OFL.txt`). QUARCCSUFFIX is a Modified Version of
Libre Caslon Text. The original copyright notice is kept in the fonts and in
`OFL.txt`.
