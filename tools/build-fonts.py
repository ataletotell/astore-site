"""Regenerates fonts.css: the site's three typefaces as small WOFF2 files embedded as base64 data: URIs.

    python tools/build-fonts.py [path to the astore repo's gui/node_modules]

The default source is ../astore/gui/node_modules next to this repository. Needs Python 3 with
fontTools and brotli (python -m pip install --user fonttools brotli).

Why: the pages used to load the fonts from Google Fonts, which tells Google every visitor's IP
address. Embedding them keeps every request on this site, and a CSS file keeps the repository
text-only (no binary font files in git).

How: each font is the Latin file from its @fontsource-variable package (SIL Open Font License 1.1,
licences in licenses/). The variable axes are pinned to the one instance the site uses
(fontTools.varLib.instancer), then the font is subset to exactly the characters in index.html and
privacy.html plus ASCII digits and basic punctuation, without hinting, and saved as WOFF2
(pyftsubset --flavor=woff2). Run it again after changing the text of either page.

The script checks that the installed packages are the versions recorded below, so the output only
changes when someone updates them on purpose (then change the versions here and run it again).
"""

import base64
import hashlib
import json
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SITE = Path(__file__).resolve().parent.parent
PAGES = ["index.html", "privacy.html"]

# family name used in style.css, source package and version, file inside it, pinned axes, weight.
FONTS = [
    {
        "family": "Fraunces",
        "package": "@fontsource-variable/fraunces",
        "version": "5.3.0",
        "file": "files/fraunces-latin-opsz-normal.woff2",
        # Titles are 21 to 46 px, all at weight 500; one optical size for all of them.
        "axes": {"wght": 500, "opsz": 36},
        "weight": 500,
    },
    {
        "family": "Instrument Sans",
        "package": "@fontsource-variable/instrument-sans",
        "version": "5.3.0",
        "file": "files/instrument-sans-latin-wght-normal.woff2",
        "axes": {"wght": 400},
        "weight": 400,
    },
    {
        "family": "JetBrains Mono",
        "package": "@fontsource-variable/jetbrains-mono",
        "version": "5.3.0",
        "file": "files/jetbrains-mono-latin-wght-normal.woff2",
        "axes": {"wght": 400},
        "weight": 400,
    },
]

# Always included, so small edits to the pages (a date, a number) still render in the right font.
EXTRA = "0123456789 .,:;!?'\"()[]-/&%@#*+=_ ·–—‘’“”…"


class TextOf(HTMLParser):
    """Collects the text a page renders (not scripts or styles; entities are decoded)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "title"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "title") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)


def page_chars():
    chars = set(EXTRA)
    for page in PAGES:
        parser = TextOf()
        parser.feed((SITE / page).read_text(encoding="utf-8"))
        chars.update("".join(parser.text))
    return "".join(sorted(c for c in chars if c.isprintable() or c == " "))


def build(font, modules, text, tmp):
    pkg_dir = modules / Path(font["package"])
    version = json.loads((pkg_dir / "package.json").read_text(encoding="utf-8"))["version"]
    if version != font["version"]:
        sys.exit(f"{font['package']} is {version}, expected {font['version']}. Install that version or update FONTS in this script.")
    src = pkg_dir / font["file"]
    sha = hashlib.sha256(src.read_bytes()).hexdigest()

    vf = TTFont(src, recalcTimestamp=False)  # keep head.modified, so the output is reproducible
    vf.flavor = None
    static = instancer.instantiateVariableFont(vf, font["axes"])
    pinned = tmp / (src.stem + ".ttf")
    static.save(pinned)

    out = tmp / (src.stem + ".subset.woff2")
    text_file = tmp / "text.txt"
    text_file.write_text(text, encoding="utf-8")
    subset.main([
        str(pinned),
        f"--text-file={text_file}",
        f"--output-file={out}",
        "--flavor=woff2",
        "--layout-features=kern,liga,calt,ccmp,locl,mark,mkmk",
        "--no-hinting",
        "--desubroutinize",
        "--name-IDs=0,1,2,3,4,5,6,13,14",
        "--name-legacy",
    ])
    data = out.read_bytes()
    return data, sha


def main():
    modules = Path(sys.argv[1]) if len(sys.argv) > 1 else SITE.parent / "astore" / "gui" / "node_modules"
    if not modules.is_dir():
        sys.exit(f"{modules} not found. Pass the astore repo's gui/node_modules (run npm ci there first).")
    text = page_chars()
    faces = []
    head = []
    total = 0
    with tempfile.TemporaryDirectory() as t:
        for font in FONTS:
            data, sha = build(font, modules, text, Path(t))
            total += len(data)
            axes = ", ".join(f"{k} {v}" for k, v in font["axes"].items())
            head.append(f"   - {font['family']}: {font['package']}@{font['version']} {font['file']} (sha256 {sha}), {axes}, {len(data)} bytes")
            faces.append(
                "@font-face {\n"
                f"  font-family: '{font['family']}';\n"
                "  font-style: normal;\n"
                f"  font-weight: {font['weight']};\n"
                "  font-display: swap;\n"
                f"  src: url(data:font/woff2;base64,{base64.b64encode(data).decode('ascii')}) format('woff2');\n"
                "}\n"
            )
    css = (
        "/* Generated by tools/build-fonts.py. Do not edit by hand: change the pages, then run it again.\n"
        "   The site's fonts, embedded so that no request leaves this site. Each is a single static\n"
        "   instance, subset to the characters of index.html and privacy.html. SIL Open Font License 1.1,\n"
        "   see licenses/.\n"
        + "\n".join(head)
        + f"\n   Characters: {text.encode('ascii', 'backslashreplace').decode('ascii').replace('*/', '* /')}\n*/\n"
        + "".join(faces)
    )
    (SITE / "fonts.css").write_text(css, encoding="utf-8", newline="\n")
    size = (SITE / "fonts.css").stat().st_size
    print(f"wrote fonts.css: {size} bytes ({total} bytes of WOFF2, {len(text)} characters)")


if __name__ == "__main__":
    main()
