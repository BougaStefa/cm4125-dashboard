# Checkmate After Dark: dashboard

One static page (`site/index.html`) with the nine number stories from the CM4125 coursework. The charts are the Plotly figures saved by notebooks 06 and 07. This repo only lays them out.

## Build

```sh
python3 build.py figures/     # writes site/index.html and copies plotly.js and the fonts next to it
```

- `figures/`: the `story*.json` files that notebooks 06 and 07 write to `data/dashboard/figures/`. The current ones come from the local rerun of both notebooks on the frozen data (20 Nov 2026), with `run_all.py --from 06 --to 07` in the analysis folder. Copy them in by hand after any rerun.
- `vendor/plotly-2.35.2.min.js`: plotly.js from the plotly 5.24.1 Python package (`plotly/package_data/plotly.min.js`), the same version Colab used. Bundled so the page works without a CDN.
- `vendor/fonts/`: Atkinson Hyperlegible (body and chart text, made by the Braille Institute for low-vision readers) and Patrick Hand (handwritten notes), latin woff2 files from Google Fonts, both under the SIL Open Font License. Copied to `site/fonts/` by the build, so no font CDN either.
- `template.html`: page layout and the small script that draws the charts.
- `style.css`: page styles, including print styles, copied into `site/` by the build.
- `export.py`: the dated PNG and PDF export (see below).
- The build stops if a figure contains raw identifiers (`opp_id`, `uuid`, `url`, PGN), or if a placeholder is left unfilled.

No Python packages are needed beyond the standard library.

## Export

```sh
uv run --with playwright python export.py OUT_DIR "Checkmate After Dark dashboard export 2026-12-05"
```

Writes a full-page PNG and a single-page PDF of the desktop layout (1280 px wide), named with the date. The current export is dated 5 Dec 2026.
