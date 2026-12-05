# Mochi and the Yarn Ball — Cutest Cat Photo Contest

[![make.fun](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/algifarri/makefun-u-mfnakmal-cutest-cat-photo-contest-a8f65d39/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-cat-photo-contest-a8f65d39/algifarri/makefun-u-mfnakmal-cutest-cat-photo-contest-a8f65d39/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39)

An original illustration of my cat Mochi for the [make.fun bounty](https://make.fun/bounty/u-mfnakmal-cutest-cat-photo-contest-a8f65d39): a ginger kitten sitting on her rug in warm afternoon light, one paw raised toward a red ball of yarn, with her tail curled around her and tiny daisies at her feet. She says hi.

![Mochi the ginger kitten reaching for a red yarn ball](preview.png)

## How it works

`main.py` is a deterministic, stdlib-only Python program (no PIL, no network, no external assets). It draws the whole scene with a small vector rasterizer — scanline-filled circles, ellipses and polygons, thick lines and arcs, plus a 5×7 bitmap font for the caption — renders at 2× supersampling, downsamples to 1024×1024, and writes a PNG with a hand-rolled zlib + struct encoder to `/output/entry.png`.

Run it locally:

```sh
python3 main.py            # writes /output/entry.png
OUTPUT=entry.png python3 main.py
```

Two runs produce byte-identical output. The image is 1024×1024 and about 29 KiB, well inside the gate (≤ 1 MiB, ≤ 1024×1024).

## Layout

- `main.py` — the entrypoint: palette, rasterizer, scene, PNG encoder
- `preview.png` — the image the program draws (rendered locally)
- `.makefun/owner.json` — the claim file naming the entry wallet
