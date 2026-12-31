# Jamzey St. portfolio

Static site for https://jamzeyst.github.io/ (repository `JamzeySt/jamzeyst.github.io`), served by GitHub Pages from `main`.
The old address, https://0jamzey0.github.io/, forwards every page here.

- Page content lives in `tools/build.py`; edit it, then run `python tools/build.py` to regenerate the HTML.
- `tools/prepare_media.py` copies and resizes gallery images from `D:/StoreAssetProjects_Media/Publishing`.
- `tools/blocks.py` draws the isometric brand blocks as SVG.

- After `prepare_media.py`, run `python tools/to_webp.py` (the JPG card/social files stay for link previews), then
  `python tools/to_avif.py`, then `python tools/build.py`.
- **Pictures:** `to_avif.py` makes each picture in several widths as AVIF, matching the WebP next to it by eye, and the page lets the
  browser take the width it shows. The WebP files are for browsers without AVIF. When a picture changes, delete its old `-NNN.avif`
  files or use `--force <slug>`.
- **CSS and scripts:** edit `css/*.css` and `js/*.js`. `build.py` makes the `.min.css` and `.min.js` files the pages load
  (`BUNDLES`), so run it after every edit and never edit those by hand.
- **Update in store review:** publish it right away as "coming soon": keep `version=`, add `soon="<new version>"` and a `new=` list to the
  asset in `build.py`, and set `NEWS` to `("Coming soon", ...)`. Once the store approves it, set `version=` and drop `soon=`.
- Fonts are self-hosted in `fonts/`.
- `build.py` also writes `404.html`, `sitemap.xml` and `robots.txt`, and puts schema.org structured data and a
  canonical link in every page. Seasonal snow is `SNOW` near the top of `build.py`; the homepage news pill is `NEWS`.
- P_Zenos shots: `python tools/prepare_zenos.py` converts `F:/P_ZeonVer1/Screenshots` into `img/pzenos/`; run
  `to_avif.py pzenos` after it.
- `blockbloom/` (the game's own section: page and privacy policy, hand-written, not made by `build.py`; to move to its own
  site later) and `app-ads.txt` at the root (AdMob reads it there; keep it). Google Play and the game link to
  `blockbloom/privacy.html`, so that address must keep working.
- Every asset's manual is at `docs/<slug>.pdf`, listed on `documentation.html` and linked from its page. When an asset or its
  manual changes, replace the PDF and update `DOCS` in `build.py`. The Unity Asset Store pages link to these addresses: never
  rename them.
- **Model viewer** (`js/viewer.js`, `css/viewer.css`, `spin/`): it plays pictures rendered beforehand. A browser that can draw a
  mesh can also save it, so no mesh or texture map is ever put here. To add a model, give its entry in `build.py` a `spin` list and
  put its files in `spin/<id>/`. A visitor gets `r2` when the viewer comes near, and the rest once they show interest in it. Files: `r0` to `r4.pack` (48 directions at 5 heights), `apart.pack` (24 steps), `poster.webp`, `thumb.webp`.
  The scripts that render and pack them stay outside this repository, next to the models.
- **Never commit a model, texture source or Unity package.** This repository is public and Git keeps every version for good.
  `.gitignore` blocks those file types, and `build.py` stops if it finds one in the folder.
