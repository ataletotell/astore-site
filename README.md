# astore-site

Public homepage and privacy policy for astore, served by GitHub Pages at https://ataletotell.github.io/astore-site/.
These URLs are entered on the Google Auth Platform Branding page for astore's OAuth client.

Plain HTML, no build step (only `fonts.css` is generated, see below). Edit `privacy.html` and update its date when the
policy changes.

The look follows the astore brand (in the astore repo, `brand/`): the coffee palette with an espresso dark mode
(`prefers-color-scheme`), Fraunces for titles, Instrument Sans for text and JetBrains Mono for code. `favicon.svg`,
`logo-mark.svg`, `logo-lockup.svg` and `logo-lockup-dark.svg` are copies of the brand files `favicon.svg`,
`logo-mark.svg`, `logo-lockup-horizontal.svg` and `logo-lockup-horizontal-dark.svg`; copy them again when the brand
changes.

The fonts are embedded in `fonts.css` as base64 WOFF2, so the pages load nothing from another site (Google Fonts
would see every visitor's IP address). Each font is pinned to the one weight the site uses and subset to the
characters of the two pages. After changing the text of a page, run `python tools/build-fonts.py` (needs Python with
`fonttools` and `brotli`, and the astore repo next to this one with `npm ci` done in `gui/`); it reads the fonts
from the `@fontsource-variable` packages there and checks their versions. The fonts are under the SIL Open Font
License 1.1: `licenses/`.
