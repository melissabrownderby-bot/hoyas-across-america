# Rebuilding hoyasacrossamerica.com

**Source of truth: `_build/src-index.html` in this repo** (since Dec 5, 2026, Melissa's decision).
The old claude.ai artifact (https://claude.ai/artifact/JZEPTkmQ6XVQzbc5mzdNbR, slug
8e2b6876-3be6-44cb-9809-edb1c0b959f0) is now a single signpost page pointing to the domain.
Do not update it with map changes and do not rebuild from it.

1. Clone this repo. Work in a scratch folder: copy `_build/build.py`, `_build/states-10m.json`,
   `_build/src-index.html`, `_build/js/` and `_build/img/` (full-size originals) into it.
2. Make the change in the scratch `src-index.html` (map data lives in the `haa-data` JSON script).
   New photos go in `img/`, EXIF stripped first (phone photos carry GPS).
3. Run: `HAA_DOMAIN=hoyasacrossamerica.com python3 build.py src-index.html site` (needs Pillow).
4. Copy the edited `src-index.html` and any new images back into `_build/`. Replace everything in the
   repo root except `.git`, `.nojekyll` and `_build/` with the contents of `site/`, commit, push to
   main. GitHub Pages deploys in a minute or two.

To preview the page before publishing, open `site/index.html` from a local web server
(`python3 -m http.server` inside `site/`).
