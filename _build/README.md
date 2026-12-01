# Rebuilding hoyasacrossamerica.com

The claude.ai map artifact is the source of truth and stays live:
https://claude.ai/artifact/JZEPTkmQ6XVQzbc5mzdNbR (slug 8e2b6876-3be6-44cb-9809-edb1c0b959f0).
Every map change is published there first. Then, in the same session, rebuild this site and push.
Both must always match.

1. Clone this repo. Work in a scratch folder: copy `_build/build.py`, `_build/states-10m.json`,
   `_build/js/` and `_build/img/` (full-size originals) into it.
2. Download the artifact's current `index.html` (read_file) into the scratch folder as `src-index.html`,
   plus any new image files into `img/`.
3. Run: `HAA_DOMAIN=hoyasacrossamerica.com python3 build.py src-index.html site`
   (needs Pillow). The build strips the artifact's "has its own home" banner.
4. Copy new images into `_build/img/` too. Replace everything in the repo root except `.git`, `.nojekyll`
   and `_build/` with the contents of `site/`, commit, push to main. GitHub Pages deploys in a minute or two.
