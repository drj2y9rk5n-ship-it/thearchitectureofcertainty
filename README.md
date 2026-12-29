# The Architecture of Certainty

The companion website for *The Architecture of Certainty*, a five-book political science fiction series by Amelia E. Porter.

Live at **https://thearchitectureofcertainty.com**, served by GitHub Pages from the `docs/` folder.

## Layout

- `docs/`: the site itself, plain HTML. Don't edit these by hand: they're built.
- `tools/build.py`: builds `docs/` from the design canvas pages (`*.dc.html`).
- `tools/dc.js`: the small runtime each page uses (codes, the Record, the story reader).
- `tools/assets/`: every image the pages use. `tools/assets.json` maps each image to its type.
- `tools/test_site.py`: clicks through every page in Chromium (Playwright).

## Rebuilding

```
python3 tools/build.py <folder with the canvas pages> docs
python3 -m http.server 8765 --directory docs   # then, in another shell:
python3 tools/test_site.py
```

The public build opens the Record and the stories at Public clearance, leaves out Proposed entries entirely, and starts the 2012 exhibit closed. The access codes live in the page code, so this is a fan-site lock, not a secret.
